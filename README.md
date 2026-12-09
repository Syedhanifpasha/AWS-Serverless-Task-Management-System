# AWS Serverless Task Management System

A Python REST API for managing personal tasks, built with **AWS Lambda, Amazon API Gateway (HTTP API), Amazon DynamoDB, and AWS SAM**.

## Architecture

`Client → API Gateway (HTTP API) → AWS Lambda (Python 3.12) → DynamoDB`

Infrastructure is defined in `template.yaml` and deployed with AWS SAM. The Lambda execution role receives only the DynamoDB permissions required for the task table.

## Features

- Create, list, update, and delete tasks (CRUD).
- JSON REST endpoints with HTTP status codes and input validation.
- DynamoDB on-demand table with a generated task ID and timestamps.
- Infrastructure as Code using AWS SAM / CloudFormation.
- Automated unit tests and GitHub Actions CI.

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/tasks` | List tasks |
| POST | `/tasks` | Create a task; JSON body: `{"title":"Learn AWS","description":"Complete Lambda basics"}` |
| PUT | `/tasks/{taskId}` | Update `title`, `description`, or `status` |
| DELETE | `/tasks/{taskId}` | Delete a task |

Allowed task statuses: `pending`, `in_progress`, `completed`.

## Run tests locally

Requires Python 3.12+.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements-dev.txt
python -m pytest -v
```

The unit tests mock DynamoDB. They validate application behavior but do not prove that an AWS account deployment or live AWS integration has succeeded.

## Deploy to AWS

Prerequisites: an AWS account, AWS CLI configured with credentials, Docker (for SAM local testing), and AWS SAM CLI.

```bash
sam validate --lint
sam build
sam deploy --guided
```

During guided deployment, choose a stack name and AWS Region, and acknowledge IAM role creation. SAM outputs the API URL after deployment.

Example requests (replace `YOUR_API_URL`):

```bash
curl YOUR_API_URL/tasks
curl -X POST YOUR_API_URL/tasks -H "Content-Type: application/json" -d '{"title":"Learn AWS","description":"Build a serverless API"}'
```

To remove resources created by this project:

```bash
sam delete
```

## Cost and security notes

- Deploying creates billable AWS resources. Review current AWS pricing and set a billing budget before deployment.
- DynamoDB uses on-demand billing; API Gateway and Lambda usage may also incur charges.
- Never commit AWS access keys, credentials, or real personal data.
- The sample API has no user authentication. Do not expose it publicly with sensitive data; add an authorizer and user-level authorization before production use.

## Project status

Source code, infrastructure template, documentation, and mocked unit tests are included. **Live AWS deployment and cloud integration testing are not claimed** until deployed and tested in an AWS account.
