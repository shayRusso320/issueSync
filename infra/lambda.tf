# ============================================================
# Lambda — issueSync webhook receiver
# ============================================================

# Zip the app source code — source from lambda/ so the app/ directory is
# preserved inside the archive, matching the `from app.xxx` import structure.
data "archive_file" "app_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda"
  output_path = "${path.module}/../lambda/app.zip"
  excludes    = ["layer", "app.zip", "layer.zip"]
}

# Zip the layer dependencies
data "archive_file" "layer_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda/layer"
  output_path = "${path.module}/../lambda/layer.zip"
}

# ---- Lambda Layer ----

resource "aws_lambda_layer_version" "dependencies" {
  filename            = data.archive_file.layer_zip.output_path
  layer_name          = "issueSync-dependencies"
  compatible_runtimes = ["python3.12"]
  source_code_hash    = data.archive_file.layer_zip.output_base64sha256
}

# ---- IAM ----

resource "aws_iam_role" "lambda_exec" {
  name = "issueSync-lambda-exec"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "lambda.amazonaws.com" }
        Action    = "sts:AssumeRole"
      }
    ]
  })

  tags = {
    Project = "issueSync"
  }
}

resource "aws_iam_role_policy_attachment" "lambda_basic_execution" {
  role       = aws_iam_role.lambda_exec.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# ---- Lambda function ----

resource "aws_lambda_function" "issue_sync" {
  function_name    = "issueSync"
  role             = aws_iam_role.lambda_exec.arn
  runtime          = "python3.12"
  handler          = "app.main.handler"
  filename         = data.archive_file.app_zip.output_path
  source_code_hash = data.archive_file.app_zip.output_base64sha256
  layers           = [aws_lambda_layer_version.dependencies.arn]

  timeout     = 30
  memory_size = 256

  environment {
    variables = {
      GITLAB_TARGET_URL        = var.gitlab_target_url
      GITLAB_TARGET_TOKEN      = var.gitlab_target_token
      GITLAB_TARGET_PROJECT_ID = var.gitlab_target_project_id
      GITLAB_SIGNING_SECRET    = var.gitlab_signing_secret
    }
  }

  tags = {
    Project = "issueSync"
  }
}
