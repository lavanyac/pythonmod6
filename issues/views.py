import json
import os

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from issues.models import CriticalIssue, Issue, LowPriorityIssue, Reporter

REPORTERS_FILE = os.path.join(settings.BASE_DIR, 'issues', 'files', 'reporters.json')
ISSUES_FILE = os.path.join(settings.BASE_DIR, 'issues', 'files', 'issues.json')


def read_json(file_path):
    if not os.path.exists(file_path):
        return []
    with open(file_path, 'r') as file:
        return json.load(file)


def write_json(file_path, data):
    with open(file_path, 'w') as file:
        json.dump(data, file, indent=4)


def next_id(records):
    return max((record['id'] for record in records), default=0) + 1


def resolve_id(data, records):
    if data.get('id') is not None:
        record_id = int(data['id'])
        if any(record['id'] == record_id for record in records):
            raise ValueError(f'ID {record_id} already exists')
        return record_id
    return next_id(records)


def parse_body(request):
    try:
        return json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError('Invalid JSON request body')


@csrf_exempt
def reporters_api(request):
    if request.method == 'GET':
        reporters = read_json(REPORTERS_FILE)
        reporter_id = request.GET.get('id')

        if reporter_id:
            try:
                reporter_id = int(reporter_id)
            except ValueError:
                return JsonResponse({'error': 'Invalid reporter ID'}, status=400)

            for reporter in reporters:
                if reporter['id'] == reporter_id:
                    return JsonResponse(reporter, status=200)
            return JsonResponse({'error': 'Reporter not found'}, status=404)

        return JsonResponse(reporters, safe=False)

    if request.method == 'POST':
        try:
            data = parse_body(request)
            reporters = read_json(REPORTERS_FILE)
            reporter = Reporter(
                id=resolve_id(data, reporters),
                name=data.get('name'),
                email=data.get('email'),
                team=data.get('team'),
            )
            reporter.validate()
            response_data = reporter.to_dict()
            reporters.append(response_data)
            write_json(REPORTERS_FILE, reporters)
            return JsonResponse(response_data, status=201)
        except ValueError as error:
            return JsonResponse({'error': str(error)}, status=400)

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@csrf_exempt
def issues_api(request):
    if request.method == 'GET':
        issues = read_json(ISSUES_FILE)
        issue_id = request.GET.get('id')
        status = request.GET.get('status')

        if issue_id:
            try:
                issue_id = int(issue_id)
            except ValueError:
                return JsonResponse({'error': 'Invalid issue ID'}, status=400)

            for issue in issues:
                if issue['id'] == issue_id:
                    return JsonResponse(issue, status=200)
            return JsonResponse({'error': 'Issue not found'}, status=404)

        if status:
            issues = [issue for issue in issues if issue['status'] == status]

        return JsonResponse(issues, safe=False)

    if request.method == 'POST':
        try:
            data = parse_body(request)
            issues = read_json(ISSUES_FILE)
            reporter_id = data.get('reporter_id')
            if reporter_id is not None:
                reporter_id = int(reporter_id)

            priority = data.get('priority')
            issue_kwargs = {
                'id': resolve_id(data, issues),
                'title': data.get('title'),
                'description': data.get('description'),
                'status': data.get('status'),
                'priority': priority,
                'reporter_id': reporter_id,
            }

            if priority == 'critical':
                issue = CriticalIssue(**issue_kwargs)
            elif priority == 'low':
                issue = LowPriorityIssue(**issue_kwargs)
            else:
                issue = Issue(**issue_kwargs)

            issue.validate()
            response_data = issue.to_dict()
            response_data['message'] = issue.describe()
            issues.append(issue.to_dict())
            write_json(ISSUES_FILE, issues)
            return JsonResponse(response_data, status=201)
        except ValueError as error:
            return JsonResponse({'error': str(error)}, status=400)

    return JsonResponse({'error': 'Method not allowed'}, status=405)
