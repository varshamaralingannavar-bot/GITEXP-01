
"""
Simple, working tests for FlaskTasks application.
"""

import unittest
import tempfile
import os
import sqlite3
import shutil
import gc
from app import app


class FlaskTasksTestCase(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()

        app.config['TESTING'] = True
        self.client = app.test_client()

        os.chdir(self.test_dir)
        self.init_test_db()

    def tearDown(self):
        self.client = None
        gc.collect()
        os.chdir(self.original_cwd)
        gc.collect()
        shutil.rmtree(self.test_dir)

    def init_test_db(self):
        conn = sqlite3.connect('todos.db')
        try:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS todos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task TEXT NOT NULL,
                    completed BOOLEAN DEFAULT FALSE,
                    parent_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (parent_id) REFERENCES todos (id)
                    ON DELETE CASCADE
                )
            ''')
            conn.commit()
        finally:
            conn.close()

    def test_index_page_loads(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'FlaskTasks', response.data)
        self.assertIn(b'No tasks yet!', response.data)

    def test_about_page_loads(self):
        response = self.client.get('/about')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'About FlaskTasks', response.data)
        self.assertIn(b'task management application', response.data)

    def test_add_task_success(self):
        response = self.client.post(
            '/add', data={'task': 'Test Task'}, follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Test Task', response.data)
        self.assertIn(b'Task added successfully!', response.data)

    def test_add_empty_task_fails(self):
        response = self.client.post(
            '/add', data={'task': ''}, follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Please enter a task!', response.data)

    def test_task_operations_workflow(self):
        response = self.client.post(
            '/add', data={'task': 'Workflow Task'}, follow_redirects=True
        )
        self.assertIn(b'Workflow Task', response.data)

        conn = sqlite3.connect('todos.db')
        try:
            task_row = conn.execute(
                'SELECT id FROM todos WHERE task = ?', ('Workflow Task',)
            ).fetchone()
            self.assertIsNotNone(task_row)
            task_id = task_row[0]
        finally:
            conn.close()

        response = self.client.post(
            f'/edit/{task_id}',
            data={'task': 'Updated Workflow Task'},
            follow_redirects=True
        )
        self.assertIn(b'Updated Workflow Task', response.data)
        self.assertIn(b'Task updated!', response.data)

        response = self.client.get(
            f'/toggle/{task_id}', follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)

        conn = sqlite3.connect('todos.db')
        try:
            completed_row = conn.execute(
                'SELECT completed FROM todos WHERE id = ?', (task_id,)
            ).fetchone()
            self.assertIsNotNone(completed_row)
            self.assertTrue(completed_row[0])
        finally:
            conn.close()

        response = self.client.get(
            f'/delete/{task_id}', follow_redirects=True
        )
        self.assertNotIn(b'Updated Workflow Task', response.data)
        self.assertIn(b'Task deleted!', response.data)

    def test_hierarchical_tasks(self):
        response = self.client.post(
            '/add', data={'task': 'Parent Task'}, follow_redirects=True
        )
        self.assertIn(b'Parent Task', response.data)

        conn = sqlite3.connect('todos.db')
        try:
            parent_id = conn.execute(
                'SELECT id FROM todos WHERE task = ?', ('Parent Task',)
            ).fetchone()[0]
        finally:
            conn.close()

        response = self.client.post(
            '/add',
            data={'task': 'Child Task', 'parent_id': parent_id},
            follow_redirects=True
        )
        self.assertIn(b'Child Task', response.data)
        self.assertIn(b'Parent Task', response.data)

        response = self.client.get(
            f'/toggle_with_children/{parent_id}', follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)

        conn = sqlite3.connect('todos.db')
        try:
            results = conn.execute(
                'SELECT completed FROM todos WHERE id IN (?, ?)',
                (parent_id, parent_id + 1)
            ).fetchall()

            for result in results:
                self.assertTrue(result[0])
        finally:
            conn.close()

    def test_database_structure(self):
        conn = sqlite3.connect('todos.db')
        try:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name='todos'"
            )
            self.assertIsNotNone(cursor.fetchone())

            columns = conn.execute('PRAGMA table_info(todos)').fetchall()
            column_names = [col[1] for col in columns]

            expected_columns = [
                'id', 'task', 'completed', 'parent_id',
                'created_at', 'updated_at'
            ]

            for col in expected_columns:
                self.assertIn(col, column_names)
        finally:
            conn.close()

    def test_error_handling(self):
        invalid_id = 99999

        response = self.client.get(
            f'/toggle/{invalid_id}', follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            f'/delete/{invalid_id}', follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            f'/edit/{invalid_id}',
            data={'task': 'Updated'},
            follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)


class BasicUITestCase(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()

        app.config['TESTING'] = True
        self.client = app.test_client()

        os.chdir(self.test_dir)

        conn = sqlite3.connect('todos.db')
        try:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS todos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task TEXT NOT NULL,
                    completed BOOLEAN DEFAULT FALSE,
                    parent_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (parent_id) REFERENCES todos (id)
                    ON DELETE CASCADE
                )
            ''')
            conn.commit()
        finally:
            conn.close()

    def tearDown(self):
        self.client = None
        gc.collect()
        os.chdir(self.original_cwd)
        gc.collect()
        shutil.rmtree(self.test_dir)

    def test_navbar_elements(self):
        response = self.client.get('/')
        self.assertIn(b'FlaskTasks', response.data)
        self.assertIn(b'Tasks', response.data)
        self.assertIn(b'About', response.data)

    def test_form_elements(self):
        response = self.client.get('/')
        self.assertIn(b'name="task"', response.data)
        self.assertIn(b'Add Task', response.data)
        self.assertIn(b'placeholder="Add a new task..."', response.data)

    def test_footer_present(self):
        response = self.client.get('/')
        self.assertIn(b'FlaskTasks. Built with Flask', response.data)

    def test_responsive_elements(self):
        response = self.client.get('/')
        self.assertIn(b'container', response.data)
        self.assertIn(b'col-lg-8', response.data)
        self.assertIn(b'btn btn-primary', response.data)


if __name__ == '__main__':
    unittest.main(verbosity=2)
