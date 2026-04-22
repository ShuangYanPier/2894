import sqlite3
import os
from datetime import datetime


class Database:
    def __init__(self, db_path="data/accounts.db"):
        self.db_path = db_path
        self._ensure_data_directory()
        self._create_tables()

    def _ensure_data_directory(self):
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _create_tables(self):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                date TEXT NOT NULL,
                description TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                type TEXT NOT NULL
            )
        ''')

        self._initialize_categories(cursor)
        conn.commit()
        conn.close()

    def _initialize_categories(self, cursor):
        income_categories = ['工资', '奖金', '投资收益', '兼职收入', '其他收入']
        expense_categories = ['餐饮', '购物', '交通', '娱乐', '居住', '医疗', '教育', '其他支出']

        for cat in income_categories:
            cursor.execute('''
                INSERT OR IGNORE INTO categories (name, type) VALUES (?, ?)
            ''', (cat, 'income'))

        for cat in expense_categories:
            cursor.execute('''
                INSERT OR IGNORE INTO categories (name, type) VALUES (?, ?)
            ''', (cat, 'expense'))

    def add_transaction(self, trans_type, amount, category, date, description=""):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO transactions (type, amount, category, date, description)
            VALUES (?, ?, ?, ?, ?)
        ''', (trans_type, amount, category, date, description))
        conn.commit()
        trans_id = cursor.lastrowid
        conn.close()
        return trans_id

    def update_transaction(self, trans_id, trans_type, amount, category, date, description=""):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE transactions
            SET type=?, amount=?, category=?, date=?, description=?, updated_at=CURRENT_TIMESTAMP
            WHERE id=?
        ''', (trans_type, amount, category, date, description, trans_id))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0

    def delete_transaction(self, trans_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM transactions WHERE id=?', (trans_id,))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0

    def get_transactions(self, start_date=None, end_date=None, trans_type=None, category=None, keyword=None):
        conn = self._get_connection()
        cursor = conn.cursor()

        query = '''
            SELECT id, type, amount, category, date, description
            FROM transactions
            WHERE 1=1
        '''
        params = []

        if start_date:
            query += ' AND date >= ?'
            params.append(start_date)

        if end_date:
            query += ' AND date <= ?'
            params.append(end_date)

        if trans_type:
            query += ' AND type = ?'
            params.append(trans_type)

        if category:
            query += ' AND category = ?'
            params.append(category)

        if keyword:
            query += ' AND (description LIKE ? OR category LIKE ?)'
            params.append(f'%{keyword}%')
            params.append(f'%{keyword}%')

        query += ' ORDER BY date DESC, id DESC'
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        transactions = []
        for row in rows:
            transactions.append({
                'id': row[0],
                'type': row[1],
                'amount': row[2],
                'category': row[3],
                'date': row[4],
                'description': row[5]
            })

        return transactions

    def get_transaction_by_id(self, trans_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, type, amount, category, date, description
            FROM transactions WHERE id=?
        ''', (trans_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                'id': row[0],
                'type': row[1],
                'amount': row[2],
                'category': row[3],
                'date': row[4],
                'description': row[5]
            }
        return None

    def get_categories(self, trans_type=None):
        conn = self._get_connection()
        cursor = conn.cursor()

        if trans_type:
            cursor.execute('SELECT name FROM categories WHERE type=? ORDER BY name', (trans_type,))
        else:
            cursor.execute('SELECT name, type FROM categories ORDER BY type, name')

        rows = cursor.fetchall()
        conn.close()

        if trans_type:
            return [row[0] for row in rows]
        else:
            return [{'name': row[0], 'type': row[1]} for row in rows]

    def get_monthly_summary(self, year, month):
        conn = self._get_connection()
        cursor = conn.cursor()

        date_pattern = f'{year}-{month:02d}-%'

        cursor.execute('''
            SELECT type, SUM(amount)
            FROM transactions
            WHERE date LIKE ?
            GROUP BY type
        ''', (date_pattern,))

        rows = cursor.fetchall()
        conn.close()

        income = 0.0
        expense = 0.0

        for row in rows:
            if row[0] == 'income':
                income = row[1] or 0.0
            elif row[0] == 'expense':
                expense = row[1] or 0.0

        return {
            'income': income,
            'expense': expense,
            'balance': income - expense
        }

    def get_yearly_summary(self, year):
        conn = self._get_connection()
        cursor = conn.cursor()

        date_pattern = f'{year}-%'

        cursor.execute('''
            SELECT type, SUM(amount)
            FROM transactions
            WHERE date LIKE ?
            GROUP BY type
        ''', (date_pattern,))

        rows = cursor.fetchall()
        conn.close()

        income = 0.0
        expense = 0.0

        for row in rows:
            if row[0] == 'income':
                income = row[1] or 0.0
            elif row[0] == 'expense':
                expense = row[1] or 0.0

        return {
            'income': income,
            'expense': expense,
            'balance': income - expense
        }

    def get_expense_by_category(self, year=None, month=None):
        conn = self._get_connection()
        cursor = conn.cursor()

        query = '''
            SELECT category, SUM(amount) as total
            FROM transactions
            WHERE type = 'expense'
        '''
        params = []

        if year and month:
            query += ' AND date LIKE ?'
            params.append(f'{year}-{month:02d}-%')
        elif year:
            query += ' AND date LIKE ?'
            params.append(f'{year}-%')

        query += ' GROUP BY category ORDER BY total DESC'

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        categories = []
        for row in rows:
            categories.append({
                'category': row[0],
                'amount': row[1] or 0.0
            })

        return categories

    def get_monthly_trend(self, year):
        conn = self._get_connection()
        cursor = conn.cursor()

        query = '''
            SELECT strftime('%m', date) as month, type, SUM(amount) as total
            FROM transactions
            WHERE date LIKE ?
            GROUP BY month, type
            ORDER BY month, type
        '''

        cursor.execute(query, (f'{year}-%',))
        rows = cursor.fetchall()
        conn.close()

        monthly_data = {}
        for row in rows:
            month = int(row[0])
            trans_type = row[1]
            amount = row[2] or 0.0

            if month not in monthly_data:
                monthly_data[month] = {'income': 0.0, 'expense': 0.0}

            monthly_data[month][trans_type] = amount

        trend = []
        for month in range(1, 13):
            data = monthly_data.get(month, {'income': 0.0, 'expense': 0.0})
            trend.append({
                'month': month,
                'income': data['income'],
                'expense': data['expense'],
                'balance': data['income'] - data['expense']
            })

        return trend

    def get_summary_by_date_range(self, start_date, end_date):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT type, SUM(amount)
            FROM transactions
            WHERE date >= ? AND date <= ?
            GROUP BY type
        ''', (start_date, end_date))

        rows = cursor.fetchall()
        conn.close()

        income = 0.0
        expense = 0.0

        for row in rows:
            if row[0] == 'income':
                income = row[1] or 0.0
            elif row[0] == 'expense':
                expense = row[1] or 0.0

        return {
            'income': income,
            'expense': expense,
            'balance': income - expense
        }

    def get_expense_by_category_by_date_range(self, start_date, end_date):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT category, SUM(amount) as total
            FROM transactions
            WHERE type = 'expense' AND date >= ? AND date <= ?
            GROUP BY category ORDER BY total DESC
        ''', (start_date, end_date))

        rows = cursor.fetchall()
        conn.close()

        categories = []
        for row in rows:
            categories.append({
                'category': row[0],
                'amount': row[1] or 0.0
            })

        return categories
