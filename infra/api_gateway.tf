# ============================================================
# API Gateway HTTP API — issueSync entry point
# ============================================================

resource "aws_apigatewayv2_api" "issue_sync" {
  name          = "issueSync"
  protocol_type = "HTTP"

  tags = {
    Project = "issueSync"
  }
}

resource "aws_apigatewayv2_integration" "lambda" {
  api_id                 = aws_apigatewayv2_api.issue_sync.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.issue_sync.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "sync_issue" {
  api_id    = aws_apigatewayv2_api.issue_sync.id
  route_key = "POST /sync-issue"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

resource "aws_apigatewayv2_route" "healthyz" {
  api_id    = aws_apigatewayv2_api.issue_sync.id
  route_key = "GET /healthyz"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

resource "aws_apigatewayv2_route" "readyz" {
  api_id    = aws_apigatewayv2_api.issue_sync.id
  route_key = "GET /readyz"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

# Default stage with throttling to cap runaway invocations
resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.issue_sync.id
  name        = "$default"
  auto_deploy = true

  default_route_settings {
    throttling_burst_limit = 10
    throttling_rate_limit  = 5
  }

  tags = {
    Project = "issueSync"
  }
}

# Allow API Gateway to invoke the Lambda function
resource "aws_lambda_permission" "api_gateway" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.issue_sync.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.issue_sync.execution_arn}/*/*"
}
