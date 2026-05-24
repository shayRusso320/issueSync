output "webhook_url" {
  description = "API Gateway URL — register this as the webhook endpoint in the source GitLab"
  value       = "${aws_apigatewayv2_stage.default.invoke_url}/sync-issue"
}
