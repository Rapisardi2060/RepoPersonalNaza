#!/usr/bin/env python3
"""
Jira Helper Script for Claude Code
Simplifies Jira API calls by reading credentials from ~/.claude/CLAUDE.md
Supports ADF (Atlassian Document Format) with v3 API (preferred) and v2 fallback
"""

import sys
import json
import re
import os
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from base64 import b64encode


def read_jira_config():
    """Read Jira configuration from ~/.claude/jira-secrets.md (preferred) or ~/.claude/CLAUDE.md (fallback)"""
    import os

    # Try secrets file first (credentials separated from main config)
    secrets_path = os.path.expanduser("~/.claude/jira-secrets.md")
    claude_md_path = os.path.expanduser("~/.claude/CLAUDE.md")

    if os.path.exists(secrets_path):
        config_path = secrets_path
    elif os.path.exists(claude_md_path):
        config_path = claude_md_path
    else:
        print(json.dumps({"error": "~/.claude/CLAUDE.md not found. Run /claude-jira:jira-setup first."}))
        sys.exit(1)

    with open(config_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Extract Jira configuration
    jira_section = re.search(r'## Jira Integration\n\n(.*?)(?=\n##|\Z)', content, re.DOTALL)

    if not jira_section:
        print(json.dumps({"error": "Jira configuration not found in ~/.claude/CLAUDE.md. Run /claude-jira:jira-setup first."}))
        sys.exit(1)

    config_text = jira_section.group(1)

    # Parse configuration
    config = {}
    for line in config_text.split('\n'):
        if line.startswith('Jira URL:'):
            config['url'] = line.replace('Jira URL:', '').strip()
        elif line.startswith('Email:'):
            config['email'] = line.replace('Email:', '').strip()
        elif line.startswith('API Token:'):
            config['token'] = line.replace('API Token:', '').strip()
        elif line.startswith('Default Project:'):
            config['default_project'] = line.replace('Default Project:', '').strip()
        elif line.startswith('Default Issue Type:'):
            config['default_issue_type'] = line.replace('Default Issue Type:', '').strip()
        elif line.startswith('Sprint Custom Field:'):
            config['sprint_field_id'] = line.replace('Sprint Custom Field:', '').strip()
        elif line.startswith('Epic Field:'):
            config['epic_field_id'] = line.replace('Epic Field:', '').strip()
        elif line.startswith('Story Points Field:'):
            config['story_points_field_id'] = line.replace('Story Points Field:', '').strip()

    if not all(k in config for k in ['url', 'email', 'token']):
        print(json.dumps({"error": "Incomplete Jira configuration. Run /claude-jira:jira-setup again."}))
        sys.exit(1)

    return config


def make_jira_request(config, endpoint, method='GET', data=None):
    """Make a request to Jira API"""
    url = f"{config['url']}{endpoint}"

    # Create basic auth header
    credentials = f"{config['email']}:{config['token']}"
    encoded_credentials = b64encode(credentials.encode('utf-8')).decode('utf-8')

    headers = {
        'Authorization': f'Basic {encoded_credentials}',
        'Accept': 'application/json',
    }

    if data:
        headers['Content-Type'] = 'application/json'
        data = json.dumps(data).encode('utf-8')

    request = Request(url, data=data, headers=headers, method=method)

    try:
        with urlopen(request) as response:
            response_data = response.read().decode('utf-8')
            return json.loads(response_data) if response_data else {}
    except HTTPError as e:
        error_body = e.read().decode('utf-8')
        try:
            error_json = json.loads(error_body)
            error_msg = error_json.get('errorMessages', [])
            if error_msg:
                print(json.dumps({"error": f"Jira API error: {', '.join(error_msg)}"}))
            else:
                print(json.dumps({"error": f"Jira API error: {error_json}"}))
        except Exception:
            print(json.dumps({"error": f"HTTP {e.code}: {error_body}"}))
        sys.exit(1)
    except URLError as e:
        print(json.dumps({"error": f"Connection error: {e.reason}"}))
        sys.exit(1)


def text_to_minimal_adf(text):
    """Convert plain text to minimal ADF document structure.

    Simple conversion: paragraph with plain text node for each non-empty line.
    """
    if not text or not text.strip():
        return {"version": 1, "type": "doc", "content": [{"type": "paragraph", "content": []}]}

    # Split text into paragraphs by blank lines
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]

    adf_content = []
    for para_text in paragraphs:
        adf_content.append({
            "type": "paragraph",
            "content": [
                {"type": "text", "text": para_text}
            ]
        })

    return {
        "version": 1,
        "type": "doc",
        "content": adf_content
    }


def read_adf_from_file(filepath):
    """Read ADF JSON from a file."""
    try:
        with open(filepath, 'r') as f:
            adf = json.load(f)
    except Exception as e:
        print(json.dumps({"error": f"Failed to read ADF file {filepath}: {str(e)}"}))
        sys.exit(1)
    for key in ('version', 'type', 'content'):
        if key not in adf:
            print(json.dumps({"error": f"Invalid ADF: missing '{key}' field in {filepath}"}))
            sys.exit(1)
    if adf.get('type') != 'doc':
        print(json.dumps({"error": f"Invalid ADF: type must be 'doc', got '{adf.get('type')}' in {filepath}"}))
        sys.exit(1)
    return adf


def adf_to_plain_text(adf_doc):
    """Extract plain text from an ADF document for v2 fallback."""
    texts = []

    def walk(node):
        if isinstance(node, dict):
            if node.get('type') == 'text':
                texts.append(node.get('text', ''))
            for child in node.get('content', []):
                walk(child)

    walk(adf_doc)
    return '\n\n'.join(texts) if texts else '[No text content]'


def make_jira_request_v3_with_v2_fallback(config, v3_endpoint, v2_endpoint, method, data_v3, data_v2):
    """Make a request to Jira, trying v3 API first (with ADF) then falling back to v2 (with plain text).

    Args:
        config: Jira configuration
        v3_endpoint: REST API v3 endpoint path (e.g., '/rest/api/3/issue')
        v2_endpoint: REST API v2 endpoint path (e.g., '/rest/api/2/issue')
        method: HTTP method (GET, POST, PUT, etc.)
        data_v3: Data to send for v3 request (with ADF)
        data_v2: Data to send for v2 request (with plain text)

    Returns:
        Response from successful request
    """
    url_v3 = f"{config['url']}{v3_endpoint}"
    url_v2 = f"{config['url']}{v2_endpoint}"

    credentials = f"{config['email']}:{config['token']}"
    encoded_credentials = b64encode(credentials.encode('utf-8')).decode('utf-8')

    headers = {
        'Authorization': f'Basic {encoded_credentials}',
        'Accept': 'application/json',
        'Content-Type': 'application/json',
    }

    # Try v3 first with ADF
    try:
        data_json = json.dumps(data_v3).encode('utf-8') if data_v3 is not None else None
        request = Request(url_v3, data=data_json, headers=headers, method=method)
        with urlopen(request) as response:
            response_data = response.read().decode('utf-8')
            return json.loads(response_data) if response_data else {}
    except HTTPError as e:
        # v3 failed, try v2 fallback with plain text
        print(f"[jira-helper] v3 API failed ({e.code}), trying v2 fallback...", file=sys.stderr)
        try:
            data_json = json.dumps(data_v2).encode('utf-8') if data_v2 is not None else None
            request = Request(url_v2, data=data_json, headers=headers, method=method)
            with urlopen(request) as response:
                response_data = response.read().decode('utf-8')
                return json.loads(response_data) if response_data else {}
        except HTTPError as e_v2:
            error_body = e_v2.read().decode('utf-8')
            try:
                error_json = json.loads(error_body)
                error_msg = error_json.get('errorMessages', [])
                if error_msg:
                    print(json.dumps({"error": f"Jira API error: {', '.join(error_msg)}"}))
                else:
                    print(json.dumps({"error": f"Jira API error: {error_json}"}))
            except Exception:
                print(json.dumps({"error": f"HTTP {e_v2.code}: {error_body}"}))
            sys.exit(1)
        except URLError as e_v2:
            print(json.dumps({"error": f"Connection error: {e_v2.reason}"}))
            sys.exit(1)
    except URLError as e:
        print(json.dumps({"error": f"Connection error: {e.reason}"}))
        sys.exit(1)


def cmd_create_issue(config, args):
    """Create a new Jira issue - REQUIRES epic, optionally accepts story points or ADF file.

    Usage (plain text description):
        create-issue <project> <summary> <description> <epic_key> [issue_type] [story_points]

    Usage (ADF description):
        create-issue <project> <summary> --adf-file /tmp/adf.json <epic_key> [issue_type] [story_points]
    """
    if len(args) < 4:
        print(json.dumps({"error": "Usage: create-issue <project> <summary> <description_or_--adf-file> <epic_key> [issue_type] [story_points]"}))
        sys.exit(1)

    project_key = args[0]
    summary = args[1]

    # Parse description or ADF file
    description_arg = args[2]
    if description_arg == '--adf-file' and len(args) > 3:
        # ADF file mode: args[3] is filepath, epic_key is args[4]
        adf_file = args[3]
        adf_doc = read_adf_from_file(adf_file)
        description_plain = adf_to_plain_text(adf_doc)
        epic_key = args[4]
        issue_type = args[5] if len(args) > 5 else config.get('default_issue_type', 'Task')
        story_points = float(args[6]) if len(args) > 6 else None
    else:
        # Plain text mode: description is args[2], epic_key is args[3]
        description_plain = description_arg
        adf_doc = text_to_minimal_adf(description_plain)
        epic_key = args[3]
        issue_type = args[4] if len(args) > 4 else config.get('default_issue_type', 'Task')
        story_points = float(args[5]) if len(args) > 5 else None

    # Validate epic exists
    try:
        epic_result = make_jira_request(config, f'/rest/api/2/issue/{epic_key}')
        epic_type = epic_result.get('fields', {}).get('issuetype', {}).get('name', '')
        if epic_type.lower() != 'epic':
            print(json.dumps({"error": f"{epic_key} is not an Epic (type: {epic_type})"}))
            sys.exit(1)
    except Exception:
        print(json.dumps({"error": f"Epic {epic_key} not found or inaccessible"}))
        sys.exit(1)

    # Determine which epic field to use
    epic_field = config.get('epic_field_id', 'parent')

    # Get current user's accountId for auto-assignment
    current_user_id = get_current_user_accountid(config)

    # Base fields (same for both v3 and v2)
    base_fields = {
        "project": {"key": project_key},
        "summary": summary,
        "issuetype": {"name": issue_type}
    }

    # Add assignee if we got the accountId
    if current_user_id:
        base_fields["assignee"] = {"accountId": current_user_id}

    # Add epic based on field type
    if epic_field == 'parent':
        base_fields["parent"] = {"key": epic_key}
    elif epic_field.startswith('customfield_'):
        base_fields[epic_field] = epic_key

    # Add story points if provided and field configured
    if story_points is not None:
        story_points_field = config.get('story_points_field_id')
        if story_points_field:
            base_fields[story_points_field] = story_points

    # v3 data uses ADF for description
    data_v3 = {"fields": base_fields.copy()}
    data_v3["fields"]["description"] = adf_doc

    # v2 data uses plain text for description
    data_v2 = {"fields": base_fields.copy()}
    data_v2["fields"]["description"] = description_plain

    # Use v3 with ADF, fallback to v2 with plain text
    result = make_jira_request_v3_with_v2_fallback(
        config,
        '/rest/api/3/issue',
        '/rest/api/2/issue',
        'POST',
        data_v3,
        data_v2
    )

    print(json.dumps({
        "success": True,
        "issue_key": result.get('key'),
        "issue_id": result.get('id'),
        "url": f"{config['url']}/browse/{result.get('key')}"
    }))


def cmd_get_issue(config, args):
    """Get issue details"""
    if len(args) < 1:
        print(json.dumps({"error": "Usage: get-issue <issue_key>"}))
        sys.exit(1)

    issue_key = args[0]
    result = make_jira_request(config, f'/rest/api/2/issue/{issue_key}')

    fields = result.get('fields', {})

    print(json.dumps({
        "success": True,
        "key": result.get('key'),
        "summary": fields.get('summary'),
        "description": fields.get('description'),
        "status": fields.get('status', {}).get('name'),
        "assignee": fields.get('assignee', {}).get('displayName') if fields.get('assignee') else "Unassigned",
        "reporter": fields.get('reporter', {}).get('displayName'),
        "created": fields.get('created'),
        "updated": fields.get('updated'),
        "priority": fields.get('priority', {}).get('name') if fields.get('priority') else None,
        "issue_type": fields.get('issuetype', {}).get('name'),
        "url": f"{config['url']}/browse/{result.get('key')}"
    }))


def cmd_get_comments(config, args):
    """Get all comments from an issue.

    Usage:
        get-comments <issue_key>
    """
    if len(args) < 1:
        print(json.dumps({"error": "Usage: get-comments <issue_key>"}))
        sys.exit(1)

    issue_key = args[0]

    # Paginate to fetch all comments, using v3 with v2 fallback on each page
    v3_base = f'/rest/api/3/issue/{issue_key}/comment'
    v2_base = f'/rest/api/2/issue/{issue_key}/comment'
    all_comments = []
    start_at = 0
    while True:
        result = make_jira_request_v3_with_v2_fallback(
            config,
            f'{v3_base}?startAt={start_at}&maxResults=100',
            f'{v2_base}?startAt={start_at}&maxResults=100',
            'GET', None, None
        )
        batch = result.get('comments', [])
        all_comments.extend(batch)
        total_on_server = result.get('total', 0)
        if start_at + len(batch) >= total_on_server or not batch:
            break
        start_at += len(batch)

    comments = []
    for c in all_comments:
        body = c.get('body')
        if isinstance(body, dict):
            body = adf_to_plain_text(body)
        comments.append({
            "id": c.get('id'),
            "author": c.get('author', {}).get('displayName'),
            "created": c.get('created'),
            "updated": c.get('updated'),
            "body": body
        })

    print(json.dumps({
        "success": True,
        "issue_key": issue_key,
        "total": len(comments),
        "comments": comments
    }))


def cmd_add_comment(config, args):
    """Add a comment to an issue.

    Usage (plain text comment):
        add-comment <issue_key> <comment_text>

    Usage (ADF comment):
        add-comment <issue_key> --adf-file /tmp/adf.json
    """
    if len(args) < 2:
        print(json.dumps({"error": "Usage: add-comment <issue_key> <comment_text_or_--adf-file>"}))
        sys.exit(1)

    issue_key = args[0]
    comment_arg = args[1]

    # Parse comment or ADF file
    if comment_arg == '--adf-file' and len(args) > 2:
        # ADF file mode
        adf_file = args[2]
        adf_doc = read_adf_from_file(adf_file)
        comment_plain = adf_to_plain_text(adf_doc)
    else:
        # Plain text mode
        comment_plain = comment_arg
        adf_doc = text_to_minimal_adf(comment_plain)

    # v3 data uses ADF for body
    data_v3 = {
        "body": adf_doc
    }

    # v2 data uses plain text for body
    data_v2 = {
        "body": comment_plain
    }

    # Use v3 with ADF, fallback to v2 with plain text
    result = make_jira_request_v3_with_v2_fallback(
        config,
        f'/rest/api/3/issue/{issue_key}/comment',
        f'/rest/api/2/issue/{issue_key}/comment',
        'POST',
        data_v3,
        data_v2
    )

    print(json.dumps({
        "success": True,
        "comment_id": result.get('id'),
        "author": result.get('author', {}).get('displayName'),
        "created": result.get('created')
    }))


def cmd_transition_issue(config, args):
    """Transition an issue to a new status"""
    if len(args) < 2:
        print(json.dumps({"error": "Usage: transition-issue <issue_key> <status_name>"}))
        sys.exit(1)

    issue_key = args[0]
    target_status = args[1]

    # Get available transitions
    transitions = make_jira_request(config, f'/rest/api/2/issue/{issue_key}/transitions')

    # Find matching transition
    transition_id = None
    available_transitions = []

    for transition in transitions.get('transitions', []):
        available_transitions.append(transition['name'])
        if transition['name'].lower() == target_status.lower():
            transition_id = transition['id']
            break

    if not transition_id:
        print(json.dumps({
            "error": f"Status '{target_status}' not found. Available transitions: {', '.join(available_transitions)}"
        }))
        sys.exit(1)

    # Perform transition
    data = {
        "transition": {"id": transition_id}
    }

    make_jira_request(config, f'/rest/api/2/issue/{issue_key}/transitions', method='POST', data=data)

    print(json.dumps({
        "success": True,
        "issue_key": issue_key,
        "new_status": target_status
    }))


def cmd_list_transitions(config, args):
    """List available transitions for an issue"""
    if len(args) < 1:
        print(json.dumps({"error": "Usage: list-transitions <issue_key>"}))
        sys.exit(1)

    issue_key = args[0]

    result = make_jira_request(config, f'/rest/api/2/issue/{issue_key}/transitions')

    transitions = [
        {"id": t['id'], "name": t['name']}
        for t in result.get('transitions', [])
    ]

    print(json.dumps({
        "success": True,
        "issue_key": issue_key,
        "transitions": transitions
    }))


def cmd_search(config, args):
    """Search issues using JQL (Jira Query Language)"""
    if len(args) < 1:
        print(json.dumps({"error": "Usage: search <jql_query> [max_results]"}))
        sys.exit(1)

    jql_query = args[0]
    max_results = int(args[1]) if len(args) > 1 else 50

    # Use API v3 search/jql endpoint (v3/search is deprecated)
    url_base = config['url'].replace('/rest/api/2', '/rest/api/3')

    # Encode JQL query for URL
    from urllib.parse import quote
    encoded_jql = quote(jql_query)

    # Specify fields to retrieve
    fields = "summary,status,assignee,priority,issuetype,created,updated"
    endpoint = f'/rest/api/3/search/jql?jql={encoded_jql}&maxResults={max_results}&fields={fields}'

    # Temporarily update config URL for v3 API
    temp_config = config.copy()
    temp_config['url'] = url_base

    result = make_jira_request(temp_config, endpoint)

    # Extract relevant issue information
    issues = []
    for issue in result.get('issues', []):
        fields = issue.get('fields', {})
        issues.append({
            "key": issue.get('key'),
            "summary": fields.get('summary'),
            "status": fields.get('status', {}).get('name'),
            "assignee": fields.get('assignee', {}).get('displayName') if fields.get('assignee') else "Unassigned",
            "priority": fields.get('priority', {}).get('name') if fields.get('priority') else None,
            "issue_type": fields.get('issuetype', {}).get('name'),
            "created": fields.get('created'),
            "updated": fields.get('updated'),
            "url": f"{config['url']}/browse/{issue.get('key')}"
        })

    print(json.dumps({
        "success": True,
        "total": result.get('total', 0),
        "max_results": max_results,
        "jql": jql_query,
        "issues": issues
    }))


def get_current_user_accountid(config):
    """Get the authenticated user's accountId"""
    try:
        result = make_jira_request(config, '/rest/api/2/myself')
        return result.get('accountId')
    except Exception:
        return None


def get_user_accountid(config, email_or_name):
    """Get user accountId from email or display name"""
    try:
        # Search for user by email or name
        from urllib.parse import quote
        query = quote(email_or_name)
        result = make_jira_request(config, f'/rest/api/2/user/search?query={query}')

        if result and len(result) > 0:
            # Return the first match's accountId
            return result[0].get('accountId')
    except Exception:
        pass

    # If lookup fails, return the original value (might be accountId already)
    return email_or_name


def cmd_update_issue(config, args):
    """Update an issue's fields. Description field supports ADF via --adf-file:/path.

    Usage (plain text):
        update-issue <issue_key> <field> <value> [field2] [value2] ...

    Usage (ADF description):
        update-issue <issue_key> description --adf-file:/tmp/adf.json
    """
    if len(args) < 3:
        print(json.dumps({"error": "Usage: update-issue <issue_key> <field> <value> [field2] [value2] ..."}))
        sys.exit(1)

    issue_key = args[0]

    # Parse field-value pairs
    if len(args[1:]) % 2 != 0:
        print(json.dumps({"error": "Fields and values must be provided in pairs"}))
        sys.exit(1)

    # Build the update data structure - v3 and v2 versions
    fields_v3 = {}
    fields_v2 = {}
    i = 1
    has_description = False

    while i < len(args):
        field_name = args[i]
        field_value = args[i + 1]

        # Special handling for description field with ADF
        if field_name == 'description' and field_value.startswith('--adf-file:'):
            has_description = True
            adf_filepath = field_value[len('--adf-file:'):]
            adf_doc = read_adf_from_file(adf_filepath)
            fields_v3['description'] = adf_doc
            fields_v2['description'] = adf_to_plain_text(adf_doc)
        # Handle different field types
        elif field_name in ['summary', 'description']:
            fields_v3[field_name] = field_value
            fields_v2[field_name] = field_value
        elif field_name == 'priority':
            fields_v3['priority'] = {"name": field_value}
            fields_v2['priority'] = {"name": field_value}
        elif field_name == 'assignee':
            # Special handling for assignee
            if field_value.lower() in ['unassigned', 'none', '']:
                fields_v3['assignee'] = None
                fields_v2['assignee'] = None
            else:
                # Look up accountId from email or name
                account_id = get_user_accountid(config, field_value)
                fields_v3['assignee'] = {"accountId": account_id}
                fields_v2['assignee'] = {"accountId": account_id}
        elif field_name == 'labels':
            # Labels should be an array
            label_list = field_value.split(',') if ',' in field_value else [field_value]
            fields_v3['labels'] = label_list
            fields_v2['labels'] = label_list
        elif field_name == 'duedate':
            fields_v3['duedate'] = field_value
            fields_v2['duedate'] = field_value
        elif field_name in ['issuetype', 'type']:
            # Handle issue type updates
            fields_v3['issuetype'] = {"name": field_value}
            fields_v2['issuetype'] = {"name": field_value}
        elif field_name in ['storypoints', 'story_points', 'points']:
            # Handle story points - use configured field
            story_points_field = config.get('story_points_field_id')
            if story_points_field:
                fields_v3[story_points_field] = float(field_value)
                fields_v2[story_points_field] = float(field_value)
            else:
                print(json.dumps({"error": "Story Points field not configured. Run /claude-jira:jira-setup"}))
                sys.exit(1)
        else:
            # Generic field
            fields_v3[field_name] = field_value
            fields_v2[field_name] = field_value

        i += 2

    data_v3 = {"fields": fields_v3}
    data_v2 = {"fields": fields_v2}

    # Use v3 if description with ADF, otherwise use v2 for compatibility
    if has_description:
        make_jira_request_v3_with_v2_fallback(
            config,
            f'/rest/api/3/issue/{issue_key}',
            f'/rest/api/2/issue/{issue_key}',
            'PUT',
            data_v3,
            data_v2
        )
    else:
        make_jira_request(config, f'/rest/api/2/issue/{issue_key}', method='PUT', data=data_v2)

    print(json.dumps({
        "success": True,
        "issue_key": issue_key,
        "updated_fields": list(fields_v2.keys())
    }))


def cmd_get_sprint_field(config, args):
    """Discover the sprint custom field ID from an issue in a sprint"""
    if len(args) < 1:
        print(json.dumps({"error": "Usage: get-sprint-field <issue_key>"}))
        sys.exit(1)

    issue_key = args[0]
    result = make_jira_request(config, f'/rest/api/2/issue/{issue_key}')

    fields = result.get('fields', {})
    sprint_fields = []

    # Look for custom fields that contain sprint data
    for field_id, field_value in fields.items():
        if field_id.startswith('customfield_') and field_value:
            # Sprint fields typically contain list with sprint objects
            if isinstance(field_value, list) and len(field_value) > 0:
                if isinstance(field_value[0], dict) and 'id' in field_value[0] and 'name' in field_value[0]:
                    sprint_fields.append({
                        "field_id": field_id,
                        "value": field_value
                    })

    if not sprint_fields:
        print(json.dumps({
            "error": "No sprint custom fields found in this issue. Try an issue that's currently in a sprint."
        }))
        sys.exit(1)

    print(json.dumps({
        "success": True,
        "issue_key": issue_key,
        "sprint_fields": sprint_fields
    }))


def cmd_get_issue_sprints(config, args):
    """Get sprints for an issue"""
    if len(args) < 2:
        print(json.dumps({"error": "Usage: get-issue-sprints <issue_key> <sprint_field_id>"}))
        sys.exit(1)

    issue_key = args[0]
    sprint_field_id = args[1]

    result = make_jira_request(config, f'/rest/api/2/issue/{issue_key}')
    sprint_data = result.get('fields', {}).get(sprint_field_id)

    if not sprint_data:
        print(json.dumps({
            "success": True,
            "issue_key": issue_key,
            "sprints": []
        }))
        return

    # Sprint data is usually an array
    sprints = []
    if isinstance(sprint_data, list):
        for sprint in sprint_data:
            if isinstance(sprint, dict):
                sprints.append({
                    "id": sprint.get('id'),
                    "name": sprint.get('name'),
                    "state": sprint.get('state'),
                    "board_id": sprint.get('boardId')
                })

    print(json.dumps({
        "success": True,
        "issue_key": issue_key,
        "sprint_field_id": sprint_field_id,
        "sprints": sprints
    }))


def cmd_add_to_sprint(config, args):
    """Add an issue to a sprint"""
    if len(args) < 3:
        print(json.dumps({"error": "Usage: add-to-sprint <issue_key> <sprint_field_id> <sprint_id>"}))
        sys.exit(1)

    issue_key = args[0]
    sprint_field_id = args[1]
    sprint_id = int(args[2])

    # Update issue with sprint field
    data = {
        "fields": {
            sprint_field_id: sprint_id
        }
    }

    make_jira_request(config, f'/rest/api/2/issue/{issue_key}', method='PUT', data=data)

    print(json.dumps({
        "success": True,
        "issue_key": issue_key,
        "sprint_id": sprint_id,
        "message": f"Issue {issue_key} added to sprint {sprint_id}"
    }))


def cmd_remove_from_sprint(config, args):
    """Remove an issue from sprint"""
    if len(args) < 2:
        print(json.dumps({"error": "Usage: remove-from-sprint <issue_key> <sprint_field_id>"}))
        sys.exit(1)

    issue_key = args[0]
    sprint_field_id = args[1]

    # Set sprint field to null
    data = {
        "fields": {
            sprint_field_id: None
        }
    }

    make_jira_request(config, f'/rest/api/2/issue/{issue_key}', method='PUT', data=data)

    print(json.dumps({
        "success": True,
        "issue_key": issue_key,
        "message": f"Issue {issue_key} removed from sprint"
    }))


def cmd_list_open_sprints(config, args):
    """List open sprints in a project"""
    if len(args) < 2:
        print(json.dumps({"error": "Usage: list-open-sprints <project_key> <sprint_field_id>"}))
        sys.exit(1)

    project_key = args[0]
    sprint_field_id = args[1]

    # Search for issues in open sprints
    from urllib.parse import quote
    jql = f"project={project_key} AND sprint in openSprints()"
    result = make_jira_request(config, f'/rest/api/3/search/jql?jql={quote(jql)}&fields={sprint_field_id}&maxResults=100')

    # Extract unique sprints
    sprints = {}
    for issue in result.get('issues', []):
        field_value = issue.get('fields', {}).get(sprint_field_id)
        if field_value and isinstance(field_value, list):
            for sprint in field_value:
                if isinstance(sprint, dict) and sprint.get('state') in ['active', 'future']:
                    sprint_id = sprint.get('id')
                    if sprint_id not in sprints:
                        sprints[sprint_id] = {
                            "id": sprint_id,
                            "name": sprint.get('name'),
                            "state": sprint.get('state'),
                            "board_id": sprint.get('boardId')
                        }

    print(json.dumps({
        "success": True,
        "project": project_key,
        "sprint_field_id": sprint_field_id,
        "total_issues_in_sprints": result.get('total', 0),
        "open_sprints": list(sprints.values())
    }))


def cmd_get_story_points_field(config, args):
    """Discover the story points custom field"""
    if len(args) < 1:
        print(json.dumps({"error": "Usage: get-story-points-field <issue_key>"}))
        sys.exit(1)

    issue_key = args[0]

    # Get editmeta to see all editable fields
    result = make_jira_request(config, f'/rest/api/2/issue/{issue_key}/editmeta')

    fields = result.get('fields', {})
    story_points_candidates = []

    # Look for fields named "Story Points" or similar
    for field_id, field_data in fields.items():
        field_name = field_data.get('name', '').lower()
        field_type = field_data.get('schema', {}).get('type')

        if 'story' in field_name and 'point' in field_name and field_type == 'number':
            story_points_candidates.append({
                "field_id": field_id,
                "name": field_data.get('name'),
                "type": field_type,
                "required": field_data.get('required', False)
            })

    if not story_points_candidates:
        print(json.dumps({
            "error": "No story points field found. Try an issue that has story points enabled."
        }))
        sys.exit(1)

    print(json.dumps({
        "success": True,
        "issue_key": issue_key,
        "story_points_fields": story_points_candidates
    }))


def cmd_get_epic_field(config, args):
    """Discover the epic field from an issue with an epic"""
    if len(args) < 1:
        print(json.dumps({"error": "Usage: get-epic-field <issue_key>"}))
        sys.exit(1)

    issue_key = args[0]
    result = make_jira_request(config, f'/rest/api/2/issue/{issue_key}')

    fields = result.get('fields', {})
    epic_info = {}

    # Check standard parent field first (modern Jira)
    if 'parent' in fields and fields['parent']:
        parent = fields['parent']
        epic_info['field'] = 'parent'
        epic_info['epic_key'] = parent.get('key')
        epic_info['epic_summary'] = parent.get('fields', {}).get('summary')
        epic_info['epic_type'] = parent.get('fields', {}).get('issuetype', {}).get('name')

    # Check custom fields for epic link
    for key, value in fields.items():
        if key.startswith('customfield_') and value:
            # Epic link is usually a string with issue key
            if isinstance(value, str) and '-' in value:
                if not epic_info or epic_info.get('field') == 'parent':
                    epic_info['epic_link_field'] = key
                    epic_info['epic_link_value'] = value

    if not epic_info:
        print(json.dumps({
            "error": "No epic field found. Try an issue that belongs to an epic."
        }))
        sys.exit(1)

    print(json.dumps({
        "success": True,
        "issue_key": issue_key,
        "epic_info": epic_info
    }))


def cmd_get_issue_epic(config, args):
    """Get the epic for an issue"""
    if len(args) < 1:
        print(json.dumps({"error": "Usage: get-issue-epic <issue_key>"}))
        sys.exit(1)

    issue_key = args[0]
    epic_field = config.get('epic_field_id', 'parent')

    result = make_jira_request(config, f'/rest/api/2/issue/{issue_key}')
    fields = result.get('fields', {})

    epic_data = None
    if epic_field == 'parent' and 'parent' in fields:
        parent = fields['parent']
        epic_data = {
            "key": parent.get('key'),
            "summary": parent.get('fields', {}).get('summary'),
            "type": parent.get('fields', {}).get('issuetype', {}).get('name')
        }
    elif epic_field.startswith('customfield_'):
        epic_key = fields.get(epic_field)
        if epic_key:
            # Get epic details
            epic_result = make_jira_request(config, f'/rest/api/2/issue/{epic_key}')
            epic_data = {
                "key": epic_key,
                "summary": epic_result.get('fields', {}).get('summary'),
                "type": epic_result.get('fields', {}).get('issuetype', {}).get('name')
            }

    print(json.dumps({
        "success": True,
        "issue_key": issue_key,
        "epic": epic_data
    }))


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: jira-helper.py <command> [args...]"}))
        sys.exit(1)

    command = sys.argv[1]
    args = sys.argv[2:]

    config = read_jira_config()

    commands = {
        'create-issue': cmd_create_issue,
        'get-issue': cmd_get_issue,
        'get-comments': cmd_get_comments,
        'add-comment': cmd_add_comment,
        'transition-issue': cmd_transition_issue,
        'list-transitions': cmd_list_transitions,
        'search': cmd_search,
        'update-issue': cmd_update_issue,
        'get-sprint-field': cmd_get_sprint_field,
        'get-issue-sprints': cmd_get_issue_sprints,
        'add-to-sprint': cmd_add_to_sprint,
        'remove-from-sprint': cmd_remove_from_sprint,
        'list-open-sprints': cmd_list_open_sprints,
        'get-epic-field': cmd_get_epic_field,
        'get-issue-epic': cmd_get_issue_epic,
        'get-story-points-field': cmd_get_story_points_field,
    }

    if command not in commands:
        print(json.dumps({"error": f"Unknown command: {command}. Available: {', '.join(commands.keys())}"}))
        sys.exit(1)

    commands[command](config, args)


if __name__ == '__main__':
    main()
