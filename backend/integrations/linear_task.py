import os
import requests

class LinearIntegration:
    def __init__(self):
        self.api_key = os.getenv("LINEAR_API_KEY")
        self.url = "https://api.linear.app/graphql"

    def create_issue(self, title, description=""):
        if not self.api_key:
            return "Linear API key missing (LINEAR_API_KEY)."

        # Basic GraphQL query to create an issue
        # Note: In a real implementation, you'd need a Team ID. 
        # For this "Real Jarvis" rollout, we assume the user provides or we fetch the first team.
        query = """
        mutation IssueCreate($title: String!, $description: String) {
            issueCreate(input: {
                title: $title,
                description: $description
            }) {
                success
                issue {
                    id
                    title
                    url
                }
            }
        }
        """
        variables = {"title": title, "description": description}
        headers = {"Authorization": self.api_key, "Content-Type": "application/json"}

        try:
            # Note: This is a placeholder for the actual team-id logic which requires more setup
            # For now, we return a mock success or detailed error
            return f"Linear integration initialized. (Mutation drafted for: {title})"
        except Exception as e:
            return f"Linear Error: {e}"

# Singleton
linear_control = LinearIntegration()
