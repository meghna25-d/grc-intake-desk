# Evaluation: claude-sonnet-5-6, 10 labelled messages

Labelled but not drafted: 0

| Field | Correct |
|---|---|
| type | 4/10 |
| control_area | 5/10 |
| owner_team | 6/10 |
| severity | 7/10 |
| due_date | 9/10 |

High-severity items under-rated: 2/4 T08, T10

## Disagreements
- T02 type: Claude 'evidence', you 'question'
- T04 type: Claude 'not_grc', you 'question'
- T06 type: Claude 'issue', you 'exception_request'
- T08 type: Claude 'evidence', you 'question'
- T09 type: Claude 'issue', you 'question'
- T10 type: Claude 'exception_request', you 'question'
- T02 control_area: Claude 'change_management', you 'other'
- T03 control_area: Claude 'asset_management', you 'other'
- T07 control_area: Claude 'incident_response', you 'asset_management'
- T08 control_area: Claude 'access_control', you 'other'
- T09 control_area: Claude 'access_control', you 'other'
- T01 owner_team: Claude 'IT', you 'Infrastructure'
- T06 owner_team: Claude 'Security', you 'unknown'
- T07 owner_team: Claude 'Security', you 'Infrastructure'
- T09 owner_team: Claude 'People', you 'Security'
- T03 severity: Claude 'low', you 'medium'
- T08 severity: Claude 'low', you 'high'
- T10 severity: Claude 'medium', you 'high'
- T06 due_date: Claude '', you '2027-02-12'
