
"""
Pytest configuration for FlaskTasks application.
Contains shared fixtures and database cleanup.
"""

import pytest
import tempfile
import os
import shutil
import gc

from app import app, init_db, get_db_connection


@pytest.fixture
def test_dir():
    """Create and clean up a temporary directory for each test."""
    test_dir = tempfile.mkdtemp()
    original_cwd = os.getcwd()

    os.chdir(test_dir)

    try:
        yield test_dir
    finally:
        # Return to the original directory before deleting the test folder.
        gc.collect()
        os.chdir(original_cwd)
        gc.collect()

        shutil.rmtree(test_dir)


@pytest.fixture
def client(test_dir):
    """Create a test client for the Flask application."""
    app.config['TESTING'] = True

    init_db()

    with app.test_client() as test_client:
        yield test_client


@pytest.fixture
def app_context():
    """Create an application context for testing."""
    with app.app_context():
        yield app


@pytest.fixture
def sample_task(client):
    """Create a sample task for testing."""
    response = client.post(
        '/add',
        data={'task': 'Sample test task'}
    )
    assert response.status_code == 302

    with get_db_connection() as conn:
        task_row = conn.execute(
            'SELECT id FROM todos WHERE task = ?',
            ('Sample test task',)
        ).fetchone()

        task_id = task_row[0] if task_row else 1

    return {
        'task': 'Sample test task',
        'id': task_id
    }


@pytest.fixture
def sample_hierarchy(client):
    """Create a sample task hierarchy for testing."""

    # Create parent task.
    client.post('/add', data={'task': 'Parent Task'})

    # Get parent ID.
    with get_db_connection() as conn:
        parent_row = conn.execute(
            'SELECT id FROM todos WHERE task = ?',
            ('Parent Task',)
        ).fetchone()

        parent_id = parent_row[0]

    # Create child tasks.
    client.post(
        '/add',
        data={
            'task': 'Child Task 1',
            'parent_id': parent_id
        }
    )

    client.post(
        '/add',
        data={
            'task': 'Child Task 2',
            'parent_id': parent_id
        }
    )

    return {
        'parent': {
            'task': 'Parent Task',
            'id': parent_id
        },
        'children': [
            {
                'task': 'Child Task 1',
                'id': parent_id + 1,
                'parent_id': parent_id
            },
            {
                'task': 'Child Task 2',
                'id': parent_id + 2,
                'parent_id': parent_id
            }
        ]
    }
