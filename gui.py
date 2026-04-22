import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, date
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'SimSun', 'KaiTi']
matplotlib.rcParams['axes.unicode_minus'] = False
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from database import Database


class TransactionDialog(tk.Toplevel):
    def __init__(self, parent, db, title, transaction=None):
        super().__init__(parent)
        self.db = db
        self.transaction = transaction
        self.result = None
        self.transient(parent)
        self.grab_set()
        self.geometry("400x450")
        self.title(title)
        self.center_window()
        self.create_widgets()
        if transaction:
            self.load_transaction()

    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')

    def create_widgets(self):
        frame = ttk.Frame(self, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="交易类型:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.type_var = tk.StringVar(value="expense")
        type_frame = ttk.Frame(frame)
        type_frame.grid(row=0, column=1, sticky=tk.W, pady=5)
        ttk.Radiobutton(type_frame, text="支出", value="expense", 
                       variable=self.type_var, command=self.update_categories).pack(side=tk.LEFT)
        ttk.Radiobutton(type_frame, text="收入", value="income", 
                       variable=self.type_var, command=self.update_categories).pack(side=tk.LEFT)

        ttk.Label(frame, text="金额:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.amount_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.amount_var).grid(row=1, column=1, sticky=tk.EW, pady=5)

        ttk.Label(frame, text="类别:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Combobox(frame, textvariable=self.category_var, state="readonly")
        self.category_combo.grid(row=2, column=1, sticky=tk.EW, pady=5)
        self.update_categories()

        ttk.Label(frame, text="日期:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(frame, textvariable=self.date_var).grid(row=3, column=1, sticky=tk.EW, pady=5)

        ttk.Label(frame, text="描述:").grid(row=4, column=0, sticky=tk.NW, pady=5)
        self.description_text = tk.Text(frame, height=4, width=30)
        self.description_text.grid(row=4, column=1, sticky=tk.EW, pady=5)

        button_frame = ttk.Frame(frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=20)
        ttk.Button(button_frame, text="确定", command=self.save).pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text="取消", command=self.destroy).pack(side=tk.LEFT, padx=10)

        frame.columnconfigure(1, weight=1)

    def update_categories(self):
        trans_type = self.type_var.get()
        categories = self.db.get_categories(trans_type)
        self.category_combo['values'] = categories
        if categories:
            self.category_combo.current(0)

    def load_transaction(self):
        if self.transaction:
            self.type_var.set(self.transaction['type'])
            self.amount_var.set(str(self.transaction['amount']))
            self.update_categories()
            self.category_var.set(self.transaction['category'])
            self.date_var.set(self.transaction['date'])
            if self.transaction['description']:
                self.description_text.insert(tk.END, self.transaction['description'])

    def save(self):
        try:
            amount = float(self.amount_var.get().strip())
            if amount <= 0:
                messagebox.showerror("错误", "金额必须大于0")
                return
        except ValueError:
            messagebox.showerror("错误", "请输入有效的金额")
            return

        category = self.category_var.get().strip()
        if not category:
            messagebox.showerror("错误", "请选择类别")
            return

        date_str = self.date_var.get().strip()
        try:
            transaction_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            today = datetime.now().date()
            if transaction_date > today:
                messagebox.showerror("错误", "不能添加未来时间的交易")
                return
        except ValueError:
            messagebox.showerror("错误", "日期格式应为 YYYY-MM-DD")
            return

        description = self.description_text.get("1.0", tk.END).strip()

        self.result = {
            'type': self.type_var.get(),
            'amount': amount,
            'category': category,
            'date': date_str,
            'description': description
        }
        self.destroy()


class AccountingApp:
    def __init__(self, root):
        self.root = root
        self.db = Database()
        self.root.title("个人记账工具")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)

        self.create_menu()
        self.create_main_frame()
        self.style = ttk.Style()
        self.style.theme_use('clam')

    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="添加交易", command=self.add_transaction)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)

        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self.show_about)

    def create_main_frame(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.transactions_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.transactions_tab, text="交易记录")
        self.create_transactions_tab()

        self.add_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.add_tab, text="添加交易")
        self.create_add_tab()

        self.statistics_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.statistics_tab, text="统计分析")
        self.create_statistics_tab()

    def create_transactions_tab(self):
        filter_frame = ttk.LabelFrame(self.transactions_tab, text="筛选条件", padding="10")
        filter_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(filter_frame, text="开始日期:").grid(row=0, column=0, padx=5, pady=5)
        self.start_date_var = tk.StringVar()
        ttk.Entry(filter_frame, textvariable=self.start_date_var, width=12).grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(filter_frame, text="结束日期:").grid(row=0, column=2, padx=5, pady=5)
        self.end_date_var = tk.StringVar()
        ttk.Entry(filter_frame, textvariable=self.end_date_var, width=12).grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(filter_frame, text="类型:").grid(row=0, column=4, padx=5, pady=5)
        self.filter_type_var = tk.StringVar(value="全部")
        type_combo = ttk.Combobox(filter_frame, textvariable=self.filter_type_var, 
                                   values=["全部", "收入", "支出"], width=10, state="readonly")
        type_combo.grid(row=0, column=5, padx=5, pady=5)

        ttk.Label(filter_frame, text="类别:").grid(row=0, column=6, padx=5, pady=5)
        self.filter_category_var = tk.StringVar()
        self.filter_category_combo = ttk.Combobox(filter_frame, textvariable=self.filter_category_var, 
                                                    width=12, state="readonly")
        self.filter_category_combo.grid(row=0, column=7, padx=5, pady=5)
        self.update_filter_categories()

        ttk.Label(filter_frame, text="关键词:").grid(row=0, column=8, padx=5, pady=5)
        self.keyword_var = tk.StringVar()
        ttk.Entry(filter_frame, textvariable=self.keyword_var, width=15).grid(row=0, column=9, padx=5, pady=5)

        button_frame = ttk.Frame(filter_frame)
        button_frame.grid(row=1, column=0, columnspan=10, pady=10)
        ttk.Button(button_frame, text="搜索", command=self.search_transactions).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="重置", command=self.reset_filters).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="刷新", command=self.refresh_transactions).pack(side=tk.LEFT, padx=5)

        tree_frame = ttk.Frame(self.transactions_tab)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        columns = ('id', 'type', 'amount', 'category', 'date', 'description')
        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', selectmode='browse')

        self.tree.heading('id', text='ID')
        self.tree.heading('type', text='类型')
        self.tree.heading('amount', text='金额')
        self.tree.heading('category', text='类别')
        self.tree.heading('date', text='日期')
        self.tree.heading('description', text='描述')

        self.tree.column('id', width=50)
        self.tree.column('type', width=60)
        self.tree.column('amount', width=100)
        self.tree.column('category', width=100)
        self.tree.column('date', width=100)
        self.tree.column('description', width=300)

        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        action_frame = ttk.Frame(self.transactions_tab)
        action_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(action_frame, text="添加", command=self.add_transaction).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="编辑", command=self.edit_transaction).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="删除", command=self.delete_transaction).pack(side=tk.LEFT, padx=5)

        self.summary_var = tk.StringVar()
        ttk.Label(action_frame, textvariable=self.summary_var, font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=10)

        self.refresh_transactions()

    def update_filter_categories(self):
        all_categories = self.db.get_categories()
        category_names = ["全部"] + [cat['name'] for cat in all_categories]
        self.filter_category_combo['values'] = category_names

    def create_add_tab(self):
        main_frame = ttk.Frame(self.add_tab, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        title_label = ttk.Label(main_frame, text="添加新交易", font=('Arial', 16, 'bold'))
        title_label.pack(pady=(0, 20))

        form_frame = ttk.LabelFrame(main_frame, text="交易信息", padding="20")
        form_frame.pack(fill=tk.BOTH, expand=True, padx=50)

        ttk.Label(form_frame, text="交易类型:").grid(row=0, column=0, sticky=tk.W, pady=10)
        self.add_type_var = tk.StringVar(value="expense")
        type_frame = ttk.Frame(form_frame)
        type_frame.grid(row=0, column=1, sticky=tk.W, pady=10)
        ttk.Radiobutton(type_frame, text="支出", value="expense", 
                       variable=self.add_type_var, command=self.update_add_categories).pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(type_frame, text="收入", value="income", 
                       variable=self.add_type_var, command=self.update_add_categories).pack(side=tk.LEFT, padx=10)

        ttk.Label(form_frame, text="金额:").grid(row=1, column=0, sticky=tk.W, pady=10)
        self.add_amount_var = tk.StringVar()
        amount_frame = ttk.Frame(form_frame)
        amount_frame.grid(row=1, column=1, sticky=tk.EW, pady=10)
        ttk.Entry(amount_frame, textvariable=self.add_amount_var, font=('Arial', 12), width=20).pack(side=tk.LEFT)
        ttk.Label(amount_frame, text="元", font=('Arial', 12)).pack(side=tk.LEFT, padx=5)

        ttk.Label(form_frame, text="类别:").grid(row=2, column=0, sticky=tk.W, pady=10)
        self.add_category_var = tk.StringVar()
        self.add_category_combo = ttk.Combobox(form_frame, textvariable=self.add_category_var, 
                                                 state="readonly", font=('Arial', 12), width=18)
        self.add_category_combo.grid(row=2, column=1, sticky=tk.W, pady=10)
        self.update_add_categories()

        ttk.Label(form_frame, text="日期:").grid(row=3, column=0, sticky=tk.W, pady=10)
        self.add_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(form_frame, textvariable=self.add_date_var, font=('Arial', 12), width=20).grid(row=3, column=1, sticky=tk.W, pady=10)

        ttk.Label(form_frame, text="描述:").grid(row=4, column=0, sticky=tk.NW, pady=10)
        self.add_description_text = tk.Text(form_frame, height=4, width=40, font=('Arial', 11))
        self.add_description_text.grid(row=4, column=1, sticky=tk.W, pady=10)

        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=30)
        ttk.Button(button_frame, text="保存交易", command=self.save_new_transaction).pack(side=tk.LEFT, padx=20)
        ttk.Button(button_frame, text="重置表单", command=self.reset_add_form).pack(side=tk.LEFT, padx=20)

        form_frame.columnconfigure(1, weight=1)

    def update_add_categories(self):
        trans_type = self.add_type_var.get()
        categories = self.db.get_categories(trans_type)
        self.add_category_combo['values'] = categories
        if categories:
            self.add_category_combo.current(0)

    def create_statistics_tab(self):
        control_frame = ttk.LabelFrame(self.statistics_tab, text="统计设置", padding="10")
        control_frame.pack(fill=tk.X, padx=10, pady=10)

        self.stat_mode_var = tk.StringVar(value="year")
        mode_frame = ttk.Frame(control_frame)
        mode_frame.grid(row=0, column=0, columnspan=10, pady=5, sticky=tk.W)
        ttk.Label(mode_frame, text="统计模式:").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(mode_frame, text="全年统计", value="year", 
                       variable=self.stat_mode_var, command=self._toggle_stat_controls).pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(mode_frame, text="单月统计", value="month", 
                       variable=self.stat_mode_var, command=self._toggle_stat_controls).pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(mode_frame, text="跨月统计", value="range", 
                       variable=self.stat_mode_var, command=self._toggle_stat_controls).pack(side=tk.LEFT, padx=10)

        self.year_month_frame = ttk.Frame(control_frame)
        self.year_month_frame.grid(row=1, column=0, columnspan=10, pady=5, sticky=tk.W)

        ttk.Label(self.year_month_frame, text="年份:").grid(row=0, column=0, padx=5, pady=5)
        self.stat_year_var = tk.StringVar(value=str(datetime.now().year))
        self.stat_year_entry = ttk.Entry(self.year_month_frame, textvariable=self.stat_year_var, width=8)
        self.stat_year_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(self.year_month_frame, text="月份:").grid(row=0, column=2, padx=5, pady=5)
        self.stat_month_var = tk.StringVar(value="全年")
        months = ["全年"] + [str(m) for m in range(1, 13)]
        self.stat_month_combo = ttk.Combobox(self.year_month_frame, textvariable=self.stat_month_var, 
                                               values=months, width=6, state="readonly")
        self.stat_month_combo.grid(row=0, column=3, padx=5, pady=5)

        self.range_frame = ttk.Frame(control_frame)
        self.range_frame.grid(row=1, column=0, columnspan=10, pady=5, sticky=tk.W)

        ttk.Label(self.range_frame, text="开始日期:").grid(row=0, column=0, padx=5, pady=5)
        self.stat_start_date_var = tk.StringVar(value=f"{datetime.now().year}-01-01")
        ttk.Entry(self.range_frame, textvariable=self.stat_start_date_var, width=12).grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(self.range_frame, text="结束日期:").grid(row=0, column=2, padx=5, pady=5)
        self.stat_end_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(self.range_frame, textvariable=self.stat_end_date_var, width=12).grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(self.range_frame, text="(格式: YYYY-MM-DD)").grid(row=0, column=4, padx=5, pady=5)

        button_frame = ttk.Frame(control_frame)
        button_frame.grid(row=2, column=0, columnspan=10, pady=10)
        ttk.Button(button_frame, text="生成统计", command=self.generate_statistics).pack(side=tk.LEFT, padx=20)

        self._toggle_stat_controls()

        summary_frame = ttk.LabelFrame(self.statistics_tab, text="收支汇总", padding="10")
        summary_frame.pack(fill=tk.X, padx=10, pady=5)

        self.summary_income_var = tk.StringVar(value="收入: ¥0.00")
        self.summary_expense_var = tk.StringVar(value="支出: ¥0.00")
        self.summary_balance_var = tk.StringVar(value="结余: ¥0.00")

        ttk.Label(summary_frame, textvariable=self.summary_income_var, 
                  font=('Arial', 12, 'bold'), foreground='green').pack(side=tk.LEFT, padx=40, pady=10)
        ttk.Label(summary_frame, textvariable=self.summary_expense_var, 
                  font=('Arial', 12, 'bold'), foreground='red').pack(side=tk.LEFT, padx=40, pady=10)
        ttk.Label(summary_frame, textvariable=self.summary_balance_var, 
                  font=('Arial', 12, 'bold')).pack(side=tk.LEFT, padx=40, pady=10)

        charts_frame = ttk.Frame(self.statistics_tab)
        charts_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left_frame = ttk.LabelFrame(charts_frame, text="支出类别占比", padding="5")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))

        self.pie_figure = Figure(figsize=(6, 5), dpi=100)
        self.pie_canvas = FigureCanvasTkAgg(self.pie_figure, master=left_frame)
        self.pie_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        right_frame = ttk.LabelFrame(charts_frame, text="月度趋势", padding="5")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))

        self.bar_figure = Figure(figsize=(6, 5), dpi=100)
        self.bar_canvas = FigureCanvasTkAgg(self.bar_figure, master=right_frame)
        self.bar_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.generate_statistics()

    def _toggle_stat_controls(self):
        mode = self.stat_mode_var.get()
        if mode == "range":
            self.year_month_frame.grid_remove()
            self.range_frame.grid()
        else:
            self.range_frame.grid_remove()
            self.year_month_frame.grid()

    def generate_statistics(self):
        mode = self.stat_mode_var.get()
        summary = None
        expense_categories = None
        monthly_trend = None
        year = None
        month = None
        start_date = None
        end_date = None

        if mode == "range":
            start_date = self.stat_start_date_var.get().strip()
            end_date = self.stat_end_date_var.get().strip()

            if not start_date or not end_date:
                messagebox.showerror("错误", "请输入开始日期和结束日期")
                return

            try:
                start_date_obj = datetime.strptime(start_date, "%Y-%m-%d").date()
            except ValueError:
                messagebox.showerror("错误", "开始日期格式应为 YYYY-MM-DD")
                return

            try:
                end_date_obj = datetime.strptime(end_date, "%Y-%m-%d").date()
            except ValueError:
                messagebox.showerror("错误", "结束日期格式应为 YYYY-MM-DD")
                return

            if start_date > end_date:
                messagebox.showerror("错误", "开始日期不能大于结束日期")
                return

            today = date.today()
            if start_date_obj > today:
                messagebox.showerror("错误", "开始日期不能是未来时间")
                return
            if end_date_obj > today:
                messagebox.showerror("错误", "结束日期不能是未来时间")
                return

            summary = self.db.get_summary_by_date_range(start_date, end_date)
            expense_categories = self.db.get_expense_by_category_by_date_range(start_date, end_date)

        else:
            try:
                year = int(self.stat_year_var.get().strip())
                if year < 1900 or year > 2100:
                    messagebox.showerror("错误", "请输入有效的年份")
                    return
            except ValueError:
                messagebox.showerror("错误", "请输入有效的年份")
                return

            today = date.today()
            if year > today.year:
                messagebox.showerror("错误", "不能统计未来年份的数据")
                return

            month_str = self.stat_month_var.get().strip()
            month = int(month_str) if month_str and month_str != "全年" else None

            if month:
                if year == today.year and month > today.month:
                    messagebox.showerror("错误", "不能统计未来月份的数据")
                    return

                summary = self.db.get_monthly_summary(year, month)
                expense_categories = self.db.get_expense_by_category(year, month)
            else:
                summary = self.db.get_yearly_summary(year)
                expense_categories = self.db.get_expense_by_category(year)

            monthly_trend = self.db.get_monthly_trend(year)

        self.summary_income_var.set(f"收入: ¥{summary['income']:.2f}")
        self.summary_expense_var.set(f"支出: ¥{summary['expense']:.2f}")
        self.summary_balance_var.set(f"结余: ¥{summary['balance']:.2f}")

        self.update_pie_chart(expense_categories, mode, year, month, start_date, end_date)
        self.update_bar_chart(monthly_trend, year, mode)

    def update_pie_chart(self, expense_categories, mode, year=None, month=None, start_date=None, end_date=None):
        self.pie_figure.clear()
        ax = self.pie_figure.add_subplot(111)

        if expense_categories:
            categories = [cat['category'] for cat in expense_categories]
            amounts = [cat['amount'] for cat in expense_categories]
            total = sum(amounts)

            colors = plt.cm.Set3(range(len(categories)))
            wedges, texts, autotexts = ax.pie(
                amounts, labels=categories, autopct='%1.1f%%',
                startangle=90, colors=colors
            )
            ax.axis('equal')

            if mode == "range":
                title = f"支出类别占比 ({start_date} 至 {end_date})\n总计: {total:.2f}元"
            elif month:
                title = f"支出类别占比 ({year}年{month}月)\n总计: {total:.2f}元"
            else:
                title = f"支出类别占比 ({year}年)\n总计: {total:.2f}元"

            ax.set_title(title, fontsize=12, pad=10)

            for autotext in autotexts:
                autotext.set_fontsize(9)
        else:
            ax.text(0.5, 0.5, "暂无支出数据", ha='center', va='center', fontsize=12)
            ax.axis('equal')

        self.pie_figure.tight_layout()
        self.pie_canvas.draw()

    def update_bar_chart(self, monthly_trend, year, mode):
        self.bar_figure.clear()
        ax = self.bar_figure.add_subplot(111)

        if mode == "range":
            ax.text(0.5, 0.5, "跨月统计模式下\n无月度趋势图", ha='center', va='center', fontsize=12)
            ax.set_title("跨月统计", fontsize=12, pad=10)
            ax.axis('off')
        else:
            months = [str(m) for m in range(1, 13)]
            incomes = [data['income'] for data in monthly_trend]
            expenses = [data['expense'] for data in monthly_trend]

            x = range(len(months))
            width = 0.35

            bars1 = ax.bar([i - width/2 for i in x], incomes, width, label='收入', color='green', alpha=0.7)
            bars2 = ax.bar([i + width/2 for i in x], expenses, width, label='支出', color='red', alpha=0.7)

            ax.set_xlabel('月份')
            ax.set_ylabel('金额 (元)')
            ax.set_title(f'{year}年月度收支趋势', fontsize=12, pad=10)
            ax.set_xticks(x)
            ax.set_xticklabels(months)
            ax.legend()
            ax.grid(axis='y', alpha=0.3)

        self.bar_figure.tight_layout()
        self.bar_canvas.draw()

    def refresh_transactions(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        transactions = self.db.get_transactions()
        self.display_transactions(transactions)

    def search_transactions(self):
        start_date = self.start_date_var.get().strip() or None
        end_date = self.end_date_var.get().strip() or None
        trans_type = None

        type_filter = self.filter_type_var.get().strip()
        if type_filter == "收入":
            trans_type = "income"
        elif type_filter == "支出":
            trans_type = "expense"

        category_str = self.filter_category_var.get().strip()
        category = None if category_str == "全部" or not category_str else category_str
        keyword = self.keyword_var.get().strip() or None

        if start_date:
            try:
                datetime.strptime(start_date, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("错误", "开始日期格式应为 YYYY-MM-DD")
                return

        if end_date:
            try:
                datetime.strptime(end_date, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("错误", "结束日期格式应为 YYYY-MM-DD")
                return

        transactions = self.db.get_transactions(
            start_date=start_date,
            end_date=end_date,
            trans_type=trans_type,
            category=category,
            keyword=keyword
        )

        for item in self.tree.get_children():
            self.tree.delete(item)

        self.display_transactions(transactions)

    def display_transactions(self, transactions):
        total_income = 0.0
        total_expense = 0.0

        for trans in transactions:
            type_display = "收入" if trans['type'] == 'income' else "支出"
            amount_display = f"¥{trans['amount']:.2f}"

            self.tree.insert('', tk.END, values=(
                trans['id'],
                type_display,
                amount_display,
                trans['category'],
                trans['date'],
                trans['description'] or ""
            ))

            if trans['type'] == 'income':
                total_income += trans['amount']
            else:
                total_expense += trans['amount']

        balance = total_income - total_expense
        self.summary_var.set(
            f"收入: ¥{total_income:.2f} | 支出: ¥{total_expense:.2f} | 结余: ¥{balance:.2f}"
        )

    def reset_filters(self):
        self.start_date_var.set("")
        self.end_date_var.set("")
        self.filter_type_var.set("全部")
        self.filter_category_var.set("全部")
        self.keyword_var.set("")
        self.refresh_transactions()

    def add_transaction(self):
        dialog = TransactionDialog(self.root, self.db, "添加交易")
        self.root.wait_window(dialog)
        if dialog.result:
            self.db.add_transaction(
                trans_type=dialog.result['type'],
                amount=dialog.result['amount'],
                category=dialog.result['category'],
                date=dialog.result['date'],
                description=dialog.result['description']
            )
            messagebox.showinfo("成功", "交易已添加")
            self.refresh_transactions()
            self.update_filter_categories()

    def save_new_transaction(self):
        try:
            amount = float(self.add_amount_var.get().strip())
            if amount <= 0:
                messagebox.showerror("错误", "金额必须大于0")
                return
        except ValueError:
            messagebox.showerror("错误", "请输入有效的金额")
            return

        category = self.add_category_var.get().strip()
        if not category:
            messagebox.showerror("错误", "请选择类别")
            return

        date_str = self.add_date_var.get().strip()
        try:
            transaction_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            today = datetime.now().date()
            if transaction_date > today:
                messagebox.showerror("错误", "不能添加未来时间的交易")
                return
        except ValueError:
            messagebox.showerror("错误", "日期格式应为 YYYY-MM-DD")
            return

        description = self.add_description_text.get("1.0", tk.END).strip()

        self.db.add_transaction(
            trans_type=self.add_type_var.get(),
            amount=amount,
            category=category,
            date=date_str,
            description=description
        )

        messagebox.showinfo("成功", "交易已添加")
        self.reset_add_form()
        self.refresh_transactions()
        self.update_filter_categories()

    def reset_add_form(self):
        self.add_type_var.set("expense")
        self.add_amount_var.set("")
        self.add_date_var.set(datetime.now().strftime("%Y-%m-%d"))
        self.add_description_text.delete("1.0", tk.END)
        self.update_add_categories()

    def edit_transaction(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要编辑的交易")
            return

        item = selected[0]
        values = self.tree.item(item)['values']
        trans_id = values[0]

        transaction = self.db.get_transaction_by_id(trans_id)
        if not transaction:
            messagebox.showerror("错误", "交易不存在")
            return

        dialog = TransactionDialog(self.root, self.db, "编辑交易", transaction)
        self.root.wait_window(dialog)
        if dialog.result:
            self.db.update_transaction(
                trans_id=trans_id,
                trans_type=dialog.result['type'],
                amount=dialog.result['amount'],
                category=dialog.result['category'],
                date=dialog.result['date'],
                description=dialog.result['description']
            )
            messagebox.showinfo("成功", "交易已更新")
            self.refresh_transactions()
            self.update_filter_categories()

    def delete_transaction(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要删除的交易")
            return

        item = selected[0]
        values = self.tree.item(item)['values']
        trans_id = values[0]

        if messagebox.askyesno("确认", f"确定要删除交易 ID {trans_id} 吗？"):
            if self.db.delete_transaction(trans_id):
                messagebox.showinfo("成功", "交易已删除")
                self.refresh_transactions()
            else:
                messagebox.showerror("错误", "删除失败")

    def show_about(self):
        messagebox.showinfo("关于", "个人记账工具 v1.0\n\n"
                                     "功能:\n"
                                     "- 收支记录管理\n"
                                     "- 交易查询筛选\n"
                                     "- 统计分析图表\n"
                                     "- 数据持久化存储")
