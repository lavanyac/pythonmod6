import json
import os
import tempfile

from django.test import Client, TestCase


class ApiTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.temp_dir = tempfile.mkdtemp()
        self.reporters_file = os.path.join(self.temp_dir, 'reporters.json')
        self.issues_file = os.path.join(self.temp_dir, 'issues.json')
        with open(self.reporters_file, 'w') as file:
            json.dump([], file)
        with open(self.issues_file, 'w') as file:
            json.dump([], file)

        from issues import views
        views.REPORTERS_FILE = self.reporters_file
        views.ISSUES_FILE = self.issues_file

    def test_create_reporter_and_critical_issue(self):
        issue_response = self.client.post(
            '/api/issues/',
            data=json.dumps({
                'id': 1,
                'title': 'Login button not working on mobile',
                'description': 'Users on iOS 17 cannot tap the login button',
                'status': 'open',
                'priority': 'critical',
                'reporter_id': 1,
            }),
            content_type='application/json',
        )
        self.assertEqual(issue_response.status_code, 201)
        payload = issue_response.json()
        self.assertEqual(
            payload['message'],
            '[URGENT] Login button not working on mobile — needs immediate attention',
        )

        empty_title = self.client.post(
            '/api/issues/',
            data=json.dumps({
                'id': 2,
                'title': '',
                'description': 'Missing title',
                'status': 'open',
                'priority': 'medium',
                'reporter_id': 1,
            }),
            content_type='application/json',
        )
        self.assertEqual(empty_title.status_code, 400)
        self.assertEqual(empty_title.json(), {'error': 'Title cannot be empty'})

        missing = self.client.get('/api/issues/?id=99')
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json(), {'error': 'Issue not found'})
