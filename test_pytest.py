
"""
Fixed pytest-based tests for FlaskTasks application.
Uses pytest fixtures and temporary directories.
"""

import pytest
import sqlite3
from contextlib import contextmanager
from bs4 import BeautifulSoup


@contextmanager
def db_connection():
    """Open a database connection and always close it."""
    conn = sqlite3.connect('todos.db')
    try:
        yield conn
    finally:
        conn.close()


class TestBasicFunctionality:
    """Test basic CRUD operations using pytest."""

    def test_index_page_loads(self, client):
        response = client.get('/')
        assert response.status_code == 200
        assert b'FlaskTasks' in response.data

    def test_add_task_success(self, client):
        response = client.post('/add', data={'task': 'Test Task'})
        assert response.status_code == 302

        response = client.get('/')
        assert b'Test Task' in response.data

    def test_add_empty_task_fails(self, client):
        response = client.post('/add', data={'task': ''})
        assert response.status_code == 302

        response = client.get('/')
        assert b'Please enter a task!' in response.data

    def test_toggle_task_completion(self, client, sample_task):
        task_id = sample_task['id']

        response = client.get(f'/toggle/{task_id}')
        assert response.status_code == 302

        response = client.get('/')
        soup = BeautifulSoup(response.data, 'html.parser')
        completed_task = soup.find('div', class_='completed')
        assert completed_task is not None

    def test_edit_task(self, client, sample_task):
        task_id = sample_task['id']

        response = client.post(
            f'/edit/{task_id}', data={'task': 'Updated Task'}
        )
        assert response.status_code == 302

        response = client.get('/')
        assert b'Updated Task' in response.data
        assert b'Sample test task' not in response.data

    def test_delete_task(self, client, sample_task):
        task_id = sample_task['id']

        response = client.get(f'/delete/{task_id}')
        assert response.status_code == 302

        response = client.get('/')
        assert b'Sample test task' not in response.data
        assert b'Task deleted!' in response.data


class TestHierarchicalTasks:
    """Test hierarchical task functionality."""

    def test_add_subtask(self, client):
        client.post('/add', data={'task': 'Parent Task'})

        with db_connection() as conn:
            parent_id = conn.execute(
                'SELECT id FROM todos WHERE task = ?',
                ('Parent Task',)
            ).fetchone()[0]

        response = client.post(
            '/add',
            data={'task': 'Child Task', 'parent_id': parent_id}
        )
        assert response.status_code == 302

        response = client.get('/')
        soup = BeautifulSoup(response.data, 'html.parser')

        parent_task = soup.find('div', class_='parent-todo')
        child_task = soup.find('div', class_='nested-todo')

        assert parent_task is not None
        assert child_task is not None
        assert b'1 subtask' in response.data

    def test_delete_parent_deletes_children(self, client, sample_hierarchy):
        parent_id = sample_hierarchy['parent']['id']

        response = client.get(f'/delete/{parent_id}')
        assert response.status_code == 302

        response = client.get('/')
        assert b'Parent Task' not in response.data

    def test_toggle_with_children(self, client, sample_hierarchy):
        parent_id = sample_hierarchy['parent']['id']

        response = client.get(
            f'/toggle_with_children/{parent_id}'
        )
        assert response.status_code == 302

        response = client.get('/')
        soup = BeautifulSoup(response.data, 'html.parser')
        completed_tasks = soup.find_all('div', class_='completed')
        assert len(completed_tasks) == 3


class TestTemplateRendering:
    """Test template rendering and HTML structure."""

    def test_navbar_structure(self, client):
        response = client.get('/')
        soup = BeautifulSoup(response.data, 'html.parser')

        navbar = soup.find('nav', class_='navbar')
        assert navbar is not None

        brand = navbar.find('a', class_='navbar-brand')
        assert brand is not None
        assert 'FlaskTasks' in brand.text

        nav_links = navbar.find_all('a', class_='nav-link')
        link_texts = [link.text.strip() for link in nav_links]
        assert 'Tasks' in link_texts
        assert 'About' in link_texts

    def test_form_structure(self, client):
        response = client.get('/')
        soup = BeautifulSoup(response.data, 'html.parser')

        form = soup.find('form', action='/add')
        assert form is not None
        assert form.get('method') == 'post'

        task_input = form.find('input', {'name': 'task'})
        assert task_input is not None
        assert task_input.has_attr('required')
        assert 'Add a new task' in task_input.get('placeholder', '')

        submit_btn = form.find('button', type='submit')
        assert submit_btn is not None
        assert 'Add Task' in submit_btn.get_text()

    def test_empty_state(self, client):
        response = client.get('/')
        soup = BeautifulSoup(response.data, 'html.parser')

        empty_message = soup.find('h3', class_='text-muted')
        assert empty_message is not None
        assert 'No tasks yet' in empty_message.text

        empty_icon = soup.find('i', class_='bi-clipboard-x')
        assert empty_icon is not None

    def test_task_stats_display(self, client, sample_hierarchy):
        parent_id = sample_hierarchy['parent']['id']
        child_id = parent_id + 1

        client.get(f'/toggle/{child_id}')

        response = client.get('/')
        soup = BeautifulSoup(response.data, 'html.parser')

        stats = soup.find('div', class_='todo-stats')
        assert stats is not None
        assert 'Total: 3' in stats.text
        assert 'Pending: 2' in stats.text
        assert 'Completed: 1' in stats.text


class TestAboutPage:
    """Test about page functionality."""

    def test_about_page_loads(self, client):
        response = client.get('/about')
        assert response.status_code == 200
        assert b'About FlaskTasks' in response.data

    def test_about_page_content(self, client):
        response = client.get('/about')
        soup = BeautifulSoup(response.data, 'html.parser')

        heading = soup.find('h1')
        assert heading is not None
        assert 'About FlaskTasks' in heading.text

        description = soup.find('p', class_='lead')
        assert description is not None
        assert 'task management application' in description.text

        features_list = soup.find('ul', class_='list-group-flush')
        assert features_list is not None
        features_text = features_list.get_text()
        assert 'Add, edit, and delete tasks' in features_text

        back_button = soup.find(
            'a',
            string=lambda text: text and 'Back to Tasks' in text
        )

        if not back_button:
            back_links = soup.find_all('a', href='/')
            back_button = next(
                (link for link in back_links if 'Back' in link.get_text()),
                None
            )

        assert back_button is not None, "Could not find back button to tasks"


class TestErrorHandling:
    """Test error handling and edge cases."""

    def test_invalid_task_id_toggle(self, client):
        response = client.get('/toggle/999')
        assert response.status_code == 302

    def test_invalid_task_id_delete(self, client):
        response = client.get('/delete/999')
        assert response.status_code == 302

    def test_invalid_task_id_edit(self, client):
        response = client.post(
            '/edit/999', data={'task': 'Updated'}
        )
        assert response.status_code == 302

    def test_edit_with_empty_task(self, client, sample_task):
        task_id = sample_task['id']

        response = client.post(
            f'/edit/{task_id}', data={'task': ''}
        )
        assert response.status_code == 302

        response = client.get('/')
        assert b'Sample test task' in response.data


@pytest.mark.integration
class TestFullUserJourney:
    """Integration tests covering full user workflows."""

    def test_complete_task_workflow(self, client):
        response = client.post(
            '/add', data={'task': 'Workflow Task'}
        )
        assert response.status_code == 302

        with db_connection() as conn:
            task_id = conn.execute(
                'SELECT id FROM todos WHERE task = ?',
                ('Workflow Task',)
            ).fetchone()[0]

        response = client.post(
            f'/edit/{task_id}',
            data={'task': 'Updated Workflow Task'}
        )
        assert response.status_code == 302

        response = client.get(f'/toggle/{task_id}')
        assert response.status_code == 302

        response = client.get('/')
        soup = BeautifulSoup(response.data, 'html.parser')
        completed_task = soup.find('div', class_='completed')
        assert completed_task is not None

        response = client.get(f'/delete/{task_id}')
        assert response.status_code == 302

        response = client.get('/')
        assert b'Updated Workflow Task' not in response.data
        assert b'No tasks yet!' in response.data

    def test_hierarchical_workflow(self, client):
        client.post('/add', data={'task': 'Project'})

        with db_connection() as conn:
            parent_id = conn.execute(
                'SELECT id FROM todos WHERE task = ?',
                ('Project',)
            ).fetchone()[0]

        client.post(
            '/add',
            data={'task': 'Subtask 1', 'parent_id': parent_id}
        )
        client.post(
            '/add',
            data={'task': 'Subtask 2', 'parent_id': parent_id}
        )

        response = client.get(
            f'/toggle_with_children/{parent_id}'
        )
        assert response.status_code == 302

        response = client.get('/')
        soup = BeautifulSoup(response.data, 'html.parser')
        completed_tasks = soup.find_all('div', class_='completed')
        assert len(completed_tasks) == 3

        response = client.get(
            f'/toggle_with_children/{parent_id}'
        )
        assert response.status_code == 302

        response = client.get('/')
        soup = BeautifulSoup(response.data, 'html.parser')
        completed_tasks = soup.find_all('div', class_='completed')
        assert len(completed_tasks) == 0


class TestDatabaseFunctions:
    """Test database functions directly."""

    def test_database_schema(self, client):
        with db_connection() as conn:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name='todos'"
            )
            assert cursor.fetchone() is not None

            columns = conn.execute(
                'PRAGMA table_info(todos)'
            ).fetchall()

            column_names = [col[1] for col in columns]

            expected_columns = [
                'id', 'task', 'completed',
                'parent_id', 'created_at', 'updated_at'
            ]

            for col in expected_columns:
                assert col in column_names

    def test_hierarchical_data_structure(self, client, sample_hierarchy):
        with db_connection() as conn:
            parent_result = conn.execute(
                'SELECT parent_id FROM todos WHERE task = ?',
                ('Parent Task',)
            ).fetchone()

            assert parent_result[0] is None

            children_results = conn.execute(
                'SELECT parent_id FROM todos WHERE task LIKE ?',
                ('Child Task%',)
            ).fetchall()

            for result in children_results:
                assert result[0] == sample_hierarchy['parent']['id']
