
"""
Template and UI component tests for FlaskTasks.
"""

import unittest
import tempfile
import os
import sqlite3
import shutil
import gc
from bs4 import BeautifulSoup
from app import app, init_db


class TemplateTestCase(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()

        os.chdir(self.test_dir)

        app.config['TESTING'] = True
        self.client = app.test_client()

        init_db()

    def tearDown(self):
        self.client = None
        gc.collect()
        os.chdir(self.original_cwd)
        gc.collect()
        shutil.rmtree(self.test_dir)

    def get_soup(self, url):
        response = self.client.get(url)
        return BeautifulSoup(response.data, 'html.parser')

    def test_index_page_structure(self):
        soup = self.get_soup('/')

        self.assertIsNotNone(soup.find('title'))
        self.assertIn('FlaskTasks', soup.find('title').text)

        navbar = soup.find('nav', class_='navbar')
        self.assertIsNotNone(navbar)

        brand = navbar.find('a', class_='navbar-brand')
        self.assertIsNotNone(brand)
        self.assertIn('FlaskTasks', brand.text)

        nav_links = navbar.find_all('a', class_='nav-link')
        link_texts = [link.text.strip() for link in nav_links]
        self.assertIn('Tasks', link_texts)
        self.assertIn('About', link_texts)

        main_heading = soup.find('h1')
        self.assertIsNotNone(main_heading)
        self.assertIn('FlaskTasks', main_heading.text)

        form = soup.find('form', action='/add')
        self.assertIsNotNone(form)

        task_input = form.find('input', {'name': 'task'})
        self.assertIsNotNone(task_input)
        self.assertIn('Add a new task', task_input.get('placeholder', ''))

        submit_btn = form.find('button', type='submit')
        self.assertIsNotNone(submit_btn)
        self.assertIn('Add Task', submit_btn.get_text())

        footer = soup.find('footer')
        self.assertIsNotNone(footer)
        self.assertIn('FlaskTasks', footer.text)

    def test_empty_state_display(self):
        soup = self.get_soup('/')

        empty_message = soup.find('h3', class_='text-muted')
        self.assertIsNotNone(empty_message)
        self.assertIn('No tasks yet', empty_message.text)

        empty_icon = soup.find('i', class_='bi-clipboard-x')
        self.assertIsNotNone(empty_icon)

    def test_task_display_with_data(self):
        self.client.post('/add', data={'task': 'Test task for display'})

        soup = self.get_soup('/')

        stats = soup.find('div', class_='todo-stats')
        self.assertIsNotNone(stats)
        self.assertIn('Total: 1', stats.text)
        self.assertIn('Pending: 1', stats.text)
        self.assertIn('Completed: 0', stats.text)

        task_items = soup.find_all('div', class_='todo-item')
        self.assertEqual(len(task_items), 1)

        task_item = task_items[0]

        task_text = task_item.find('span', class_='todo-text')
        self.assertIsNotNone(task_text)
        self.assertIn('Test task for display', task_text.text)

        checkbox = task_item.find('input', type='checkbox')
        self.assertIsNotNone(checkbox)
        self.assertFalse(checkbox.has_attr('checked'))

        edit_btn = task_item.find('button', class_='edit-btn')
        self.assertIsNotNone(edit_btn)

        delete_link = task_item.find(
            'a', href=lambda x: x and '/delete/' in x
        )
        self.assertIsNotNone(delete_link)

    def test_completed_task_styling(self):
        self.client.post('/add', data={'task': 'Completed task'})

        conn = sqlite3.connect('todos.db')
        try:
            task_id = conn.execute(
                'SELECT id FROM todos WHERE task = ?',
                ('Completed task',)
            ).fetchone()[0]
        finally:
            conn.close()

        self.client.get(f'/toggle/{task_id}')

        soup = self.get_soup('/')

        completed_task = soup.find('div', class_='completed')
        self.assertIsNotNone(completed_task)

        checkbox = completed_task.find('input', type='checkbox')
        self.assertIsNotNone(checkbox)
        self.assertTrue(checkbox.has_attr('checked'))

        task_text = completed_task.find(
            'span', class_='text-decoration-line-through'
        )
        self.assertIsNotNone(task_text)

    def test_subtask_display(self):
        self.client.post('/add', data={'task': 'Parent task'})

        conn = sqlite3.connect('todos.db')
        try:
            parent_id = conn.execute(
                'SELECT id FROM todos WHERE task = ?',
                ('Parent task',)
            ).fetchone()[0]
        finally:
            conn.close()

        self.client.post(
            '/add',
            data={'task': 'Child task', 'parent_id': parent_id}
        )

        soup = self.get_soup('/')

        task_items = soup.find_all('div', class_='todo-item')
        self.assertEqual(len(task_items), 2)

        parent_task = None
        child_task = None

        for item in task_items:
            if 'parent-todo' in item.get('class', []):
                parent_task = item
            elif 'nested-todo' in item.get('class', []):
                child_task = item

        self.assertIsNotNone(parent_task)
        self.assertIsNotNone(child_task)

        badge = parent_task.find('span', class_='badge')
        self.assertIsNotNone(badge)
        self.assertIn('1 subtask', badge.text)

        collapse_btn = parent_task.find(
            'button', class_='collapse-toggle'
        )
        self.assertIsNotNone(collapse_btn)

        add_subtask_btn = parent_task.find(
            'button', class_='add-subtask-btn'
        )
        self.assertIsNotNone(add_subtask_btn)

        nested_indicator = child_task.find(
            'div', class_='nested-indicator'
        )
        self.assertIsNotNone(nested_indicator)

        child_body = child_task.find('div', class_='ps-5')
        self.assertIsNotNone(child_body)

    def test_about_page_structure(self):
        soup = self.get_soup('/about')

        self.assertIsNotNone(soup.find('title'))
        self.assertIn('About - FlaskTasks', soup.find('title').text)

        main_heading = soup.find('h1')
        self.assertIsNotNone(main_heading)
        self.assertIn('About FlaskTasks', main_heading.text)

        description = soup.find('p', class_='lead')
        self.assertIsNotNone(description)
        self.assertIn(
            'task management application', description.text
        )

        features_heading = soup.find('h3', string='Features')
        self.assertIsNotNone(features_heading)

        features_list = soup.find('ul', class_='list-group-flush')
        self.assertIsNotNone(features_list)

        features_text = features_list.get_text()
        self.assertIn('Add, edit, and delete tasks', features_text)
        self.assertIn('Toggle completion status', features_text)
        self.assertIn('Responsive design', features_text)

        tech_heading = soup.find('h3', string='Technology Stack')
        self.assertIsNotNone(tech_heading)

        back_button = soup.find(
            'a', string=lambda text: text and 'Back to Tasks' in text
        )

        if not back_button:
            back_buttons = soup.find_all('a', href='/')
            back_button = next(
                (btn for btn in back_buttons if 'Tasks' in btn.get_text()),
                None
            )

        self.assertIsNotNone(
            back_button, "Could not find back to tasks button"
        )
        self.assertEqual(back_button.get('href'), '/')

    def test_form_structure(self):
        soup = self.get_soup('/')

        form = soup.find('form', action='/add')
        self.assertIsNotNone(form)
        self.assertEqual(form.get('method'), 'post')

        input_group = form.find('div', class_='input-group')
        self.assertIsNotNone(input_group)

        text_input = input_group.find(
            'input', {'name': 'task', 'type': 'text'}
        )
        self.assertIsNotNone(text_input)
        self.assertTrue(text_input.has_attr('required'))
        self.assertEqual(text_input.get('class'), ['form-control'])

        submit_btn = input_group.find('button', type='submit')
        self.assertIsNotNone(submit_btn)
        self.assertIn('btn-primary', submit_btn.get('class', []))

        icon = submit_btn.find('i', class_='bi-plus-lg')
        self.assertIsNotNone(icon)

    def test_flash_message_display(self):
        response = self.client.post(
            '/add',
            data={'task': 'Test task'},
            follow_redirects=True
        )

        soup = BeautifulSoup(response.data, 'html.parser')

        alert = soup.find('div', class_='alert')
        self.assertIsNotNone(alert)
        self.assertIn('alert-success', alert.get('class', []))
        self.assertIn('Task added successfully', alert.text)

        dismiss_btn = alert.find('button', class_='btn-close')
        self.assertIsNotNone(dismiss_btn)

    def test_responsive_classes(self):
        soup = self.get_soup('/')

        container = soup.find('div', class_='container')
        self.assertIsNotNone(container)

        col = soup.find('div', class_='col-lg-8')
        self.assertIsNotNone(col)

        html_content = str(soup)
        responsive_classes = ['col-lg-', 'd-flex', 'mb-', 'mt-']

        found_classes = [
            css_class for css_class in responsive_classes
            if css_class in html_content
        ]

        self.assertTrue(
            len(found_classes) > 0,
            f"No responsive classes found. Checked: {responsive_classes}"
        )

    def test_accessibility_attributes(self):
        soup = self.get_soup('/')

        form = soup.find('form', action='/add')
        task_input = form.find('input', {'name': 'task'})

        self.assertIsNotNone(task_input.get('placeholder'))
        self.assertTrue(task_input.has_attr('required'))

    def test_bootstrap_integration(self):
        soup = self.get_soup('/')

        bootstrap_css = soup.find(
            'link',
            href=lambda x: x and 'bootstrap' in x and 'css' in x
        )
        self.assertIsNotNone(bootstrap_css)

        bootstrap_js = soup.find(
            'script',
            src=lambda x: x and 'bootstrap' in x and 'js' in x
        )
        self.assertIsNotNone(bootstrap_js)

        bootstrap_icons = soup.find(
            'link',
            href=lambda x: x and 'bootstrap-icons' in x
        )
        self.assertIsNotNone(bootstrap_icons)

    def test_custom_css_integration(self):
        soup = self.get_soup('/')

        custom_css = soup.find('link', href='/static/css/style.css')
        self.assertIsNotNone(custom_css)

        custom_js = soup.find('script', src='/static/js/app.js')
        self.assertIsNotNone(custom_js)


if __name__ == '__main__':
    unittest.main(verbosity=2)
