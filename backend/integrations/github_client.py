import os
import requests
from typing import Optional

class GitHubClient:
    def __init__(self):
        self.token = os.getenv("GITHUB_TOKEN")
        self.base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json"
        }
    
    def create_pr(self, repo: str, title: str, head: str, base: str = "main", body: str = "") -> dict:
        """
        Create a pull request
        
        Args:
            repo: Repository in format "owner/repo"
            title: PR title
            head: Branch to merge from
            base: Branch to merge into (default: main)
            body: PR description
        """
        if not self.token:
            return {"error": "GitHub token not configured"}
        
        url = f"{self.base_url}/repos/{repo}/pulls"
        data = {
            "title": title,
            "head": head,
            "base": base,
            "body": body
        }
        
        try:
            response = requests.post(url, headers=self.headers, json=data)
            if response.status_code == 201:
                pr = response.json()
                return {
                    "status": "success",
                    "pr_number": pr["number"],
                    "url": pr["html_url"]
                }
            else:
                return {"error": f"Failed to create PR: {response.json().get('message', 'Unknown error')}"}
        except Exception as e:
            return {"error": str(e)}
    
    def list_prs(self, repo: str, state: str = "open") -> dict:
        """
        List pull requests
        
        Args:
            repo: Repository in format "owner/repo"
            state: PR state (open, closed, all)
        """
        if not self.token:
            return {"error": "GitHub token not configured"}
        
        url = f"{self.base_url}/repos/{repo}/pulls"
        params = {"state": state}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            if response.status_code == 200:
                prs = response.json()
                return {
                    "status": "success",
                    "count": len(prs),
                    "prs": [
                        {
                            "number": pr["number"],
                            "title": pr["title"],
                            "author": pr["user"]["login"],
                            "url": pr["html_url"],
                            "state": pr["state"]
                        }
                        for pr in prs
                    ]
                }
            else:
                return {"error": f"Failed to list PRs: {response.json().get('message', 'Unknown error')}"}
        except Exception as e:
            return {"error": str(e)}
    
    def merge_pr(self, repo: str, pr_number: int, merge_method: str = "merge") -> dict:
        """
        Merge a pull request
        
        Args:
            repo: Repository in format "owner/repo"
            pr_number: PR number to merge
            merge_method: merge, squash, or rebase
        """
        if not self.token:
            return {"error": "GitHub token not configured"}
        
        url = f"{self.base_url}/repos/{repo}/pulls/{pr_number}/merge"
        data = {"merge_method": merge_method}
        
        try:
            response = requests.put(url, headers=self.headers, json=data)
            if response.status_code == 200:
                return {"status": "success", "message": "PR merged successfully"}
            else:
                return {"error": f"Failed to merge PR: {response.json().get('message', 'Unknown error')}"}
        except Exception as e:
            return {"error": str(e)}
    
    def get_repo_info(self, repo: str) -> dict:
        """Get repository information"""
        if not self.token:
            return {"error": "GitHub token not configured"}
        
        url = f"{self.base_url}/repos/{repo}"
        
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                data = response.json()
                return {
                    "status": "success",
                    "name": data["name"],
                    "description": data["description"],
                    "stars": data["stargazers_count"],
                    "forks": data["forks_count"],
                    "open_issues": data["open_issues_count"]
                }
            else:
                return {"error": f"Failed to get repo info: {response.json().get('message', 'Unknown error')}"}
        except Exception as e:
            return {"error": str(e)}

# Singleton
github_client = GitHubClient()
