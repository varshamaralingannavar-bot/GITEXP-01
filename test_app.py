
"""
Fixed version of test_app.py - comprehensive Flask application tests.
"""

import unittest
import tempfile
import os
import sqlite3
import shutil
from app import app, init_db, get_todos_hierarchical


class FlaskTasksTestCase(unittest.TestCase):

    def setUp(self):
        """Set up test fixtures before each test method."""
        self.test_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()

        os.chdir(self.test_dir)

        app.config['TESTING'] = True
        self.client = app.test_client()

        init_db()

    def tearDown(self):
        """Clean up after each test method."""
        self.client = None
        os.chdir(self.original_cwd)
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_index_empty(self):
        rv = self.client.get('/')
        self.assertEqual(rv.status_code, 200)
        self.assertIn(b'No tasks yet!', rv.data)
        self.assertIn(b'FlaskTasks', rv.data)

    def test_add_task(self):
        rv = self.client.post('/add', data={'task': 'Test task'})
        self.assertEqual(rv.status_code, 302)

        rv = self.client.get('/')
        self.assertIn(b'Test task', rv.data)
        self.assertIn(b'Task added successfully!', rv.data)

    def test_add_empty_task(self):
        rv = self.client.post('/add', data={'task': ''})
        self.assertEqual(rv.status_code, 302)

        rv = self.client.get('/')
        self.assertIn(b'Please enter a task!', rv.data)

    def test_add_subtask(self):
        self.client.post('/add', data={'task': 'Parent task'})

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                'SELECT id FROM todos WHERE task = ?', ('Parent task',)
            )
            parent_id = cursor.fetchone()[0]

        rv = self.client.post(
            '/add', data={'task': 'Subtask', 'parent_id': parent_id}
        )
        self.assertEqual(rv.status_code, 302)

        rv = self.client.get('/')
        self.assertIn(b'Parent task', rv.data)
        self.assertIn(b'Subtask', rv.data)
        self.assertIn(b'1 subtask', rv.data)

    def test_toggle_task_completion(self):
        self.client.post('/add', data={'task': 'Test task'})

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                'SELECT id FROM todos WHERE task = ?', ('Test task',)
            )
            task_id = cursor.fetchone()[0]

        rv = self.client.get(f'/toggle/{task_id}')
        self.assertEqual(rv.status_code, 302)

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                'SELECT completed FROM todos WHERE id = ?', (task_id,)
            )
            completed = cursor.fetchone()[0]
            self.assertTrue(completed)

    def test_edit_task(self):
        self.client.post('/add', data={'task': 'Original task'})

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                'SELECT id FROM todos WHERE task = ?', ('Original task',)
            )
            task_id = cursor.fetchone()[0]

        rv = self.client.post(
            f'/edit/{task_id}', data={'task': 'Updated task'}
        )
        self.assertEqual(rv.status_code, 302)

        rv = self.client.get('/')
        self.assertIn(b'Updated task', rv.data)
        self.assertIn(b'Task updated!', rv.data)
        self.assertNotIn(b'Original task', rv.data)

    def test_delete_task(self):
        self.client.post('/add', data={'task': 'Task to delete'})

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                'SELECT id FROM todos WHERE task = ?', ('Task to delete',)
            )
            task_id = cursor.fetchone()[0]

        rv = self.client.get(f'/delete/{task_id}')
        self.assertEqual(rv.status_code, 302)

        rv = self.client.get('/')
        self.assertNotIn(b'Task to delete', rv.data)
        self.assertIn(b'Task deleted!', rv.data)

    def test_delete_task_with_subtasks(self):
        self.client.post('/add', data={'task': 'Parent task'})

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                'SELECT id FROM todos WHERE task = ?', ('Parent task',)
            )
            parent_id = cursor.fetchone()[0]

        self.client.post(
            '/add', data={'task': 'Subtask', 'parent_id': parent_id}
        )

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute('SELECT COUNT(*) FROM todos')
            count_before = cursor.fetchone()[0]
            self.assertEqual(count_before, 2)

        rv = self.client.get(f'/delete/{parent_id}')
        self.assertEqual(rv.status_code, 302)

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                'SELECT COUNT(*) FROM todos WHERE id = ?', (parent_id,)
            )
            parent_count = cursor.fetchone()[0]
            self.assertEqual(parent_count, 0)

    def test_toggle_with_children(self):
        self.client.post('/add', data={'task': 'Parent task'})

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                'SELECT id FROM todos WHERE task = ?', ('Parent task',)
            )
            parent_id = cursor.fetchone()[0]

        self.client.post(
            '/add', data={'task': 'Subtask', 'parent_id': parent_id}
        )

        rv = self.client.get(f'/toggle_with_children/{parent_id}')
        self.assertEqual(rv.status_code, 302)

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute('SELECT completed FROM todos')
            results = cursor.fetchall()

            for result in results:
                self.assertTrue(result[0])

    def test_about_page(self):
        rv = self.client.get('/about')
        self.assertEqual(rv.status_code, 200)
        self.assertIn(b'About FlaskTasks', rv.data)
        self.assertIn(b'task management application', rv.data)

    def test_database_initialization(self):
        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name='todos'"
            )
            table = cursor.fetchone()
            self.assertIsNotNone(table)

            cursor = conn.execute("PRAGMA table_info(todos)")
            columns = cursor.fetchall()
            column_names = [col[1] for col in columns]

            expected_columns = [
                'id', 'task', 'completed',
                'parent_id', 'created_at', 'updated_at'
            ]

            for col in expected_columns:
                self.assertIn(col, column_names)

    def test_hierarchical_task_retrieval(self):
        self.client.post('/add', data={'task': 'Parent 1'})
        self.client.post('/add', data={'task': 'Parent 2'})

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                'SELECT id FROM todos WHERE task = ?', ('Parent 1',)
            )
            parent1_id = cursor.fetchone()[0]

        self.client.post(
            '/add', data={'task': 'Child 1', 'parent_id': parent1_id}
        )
        self.client.post(
            '/add', data={'task': 'Child 2', 'parent_id': parent1_id}
        )

        todos = get_todos_hierarchical()
        self.assertEqual(len(todos), 4)

        parent_tasks = [
            todo for todo in todos if todo['parent_id'] is None
        ]

        parent1 = next(
            (t for t in parent_tasks if t['task'] == 'Parent 1'), None
        )
        parent2 = next(
            (t for t in parent_tasks if t['task'] == 'Parent 2'), None
        )

        self.assertIsNotNone(parent1)
        self.assertIsNotNone(parent2)
        self.assertEqual(parent1['child_count'], 2)
        self.assertEqual(parent2['child_count'], 0)

    def test_task_stats_display(self):
        self.client.post('/add', data={'task': 'Completed task'})
        self.client.post('/add', data={'task': 'Pending task'})

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                'SELECT id FROM todos WHERE task = ?', ('Completed task',)
            )
            task_id = cursor.fetchone()[0]

        self.client.get(f'/toggle/{task_id}')

        rv = self.client.get('/')
        self.assertIn(b'Total: 2', rv.data)
        self.assertIn(b'Pending: 1', rv.data)
        self.assertIn(b'Completed: 1', rv.data)

    def test_error_handling_invalid_ids(self):
        invalid_id = 99999

        rv = self.client.get(f'/toggle/{invalid_id}')
        self.assertEqual(rv.status_code, 302)

        rv = self.client.get(f'/delete/{invalid_id}')
        self.assertEqual(rv.status_code, 302)

        rv = self.client.post(
            f'/edit/{invalid_id}', data={'task': 'Updated'}
        )
        self.assertEqual(rv.status_code, 302)

        rv = self.client.get(f'/toggle_with_children/{invalid_id}')
        self.assertEqual(rv.status_code, 302)

    def test_flash_message_handling(self):
        rv = self.client.post(
            '/add', data={'task': ''}, follow_redirects=True
        )
        self.assertIn(b'Please enter a task!', rv.data)

        rv = self.client.post(
            '/add', data={'task': 'Valid task'}, follow_redirects=True
        )
        self.assertIn(b'Task added successfully!', rv.data)


class DatabaseFunctionsTest(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        os.chdir(self.test_dir)

    def tearDown(self):
        os.chdir(self.original_cwd)
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_init_db_creates_table(self):
        init_db()

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute("PRAGMA table_info(todos)")
            columns = cursor.fetchall()
            column_names = [col[1] for col in columns]

            expected_columns = [
                'id', 'task', 'completed',
                'parent_id', 'created_at', 'updated_at'
            ]

            for col in expected_columns:
                self.assertIn(col, column_names)

    def test_get_todos_hierarchical_empty(self):
        init_db()
        todos = get_todos_hierarchical()
        self.assertEqual(len(todos), 0)

    def test_get_todos_hierarchical_with_data(self):
        init_db()

        with sqlite3.connect('todos.db') as conn:
            cursor = conn.execute(
                'INSERT INTO todos (task) VALUES (?)', ('Parent Task',)
            )
            parent_id = cursor.lastrowid

            conn.execute(
                'INSERT INTO todos (task, parent_id) VALUES (?, ?)',
                ('Child Task', parent_id)
            )
            conn.commit()

        todos = get_todos_hierarchical()
        self.assertEqual(len(todos), 2)

        parent = next(
            (t for t in todos if t['parent_id'] is None), None
        )

        self.assertIsNotNone(parent)
        self.assertEqual(parent['task'], 'Parent Task')
        self.assertEqual(parent['child_count'], 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
