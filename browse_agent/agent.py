"""
This module defines the main ADK agent with web browsing capabilities.
"""
from google.adk.agents import Agent
from .browse_tool import navigate_site

# Define the root agent with Gemini 2.0 Flash model
root_agent = Agent(
    name="web_browsing_agent",
    model="gemini-2.0-flash",
    description="An AI agent that can browse websites and report on their content.",
    instruction=(
        "You are a helpful web browsing assistant. When given a URL, you can visit the website "
        "and interact with it using the available tools. After browsing, provide a clear summary "
        "of the actions taken and any interesting information found on the site."
    ),
    tools=[navigate_site]
)

# Add a more detailed docstring for the agent
root_agent.__doc__ = """
A web browsing agent that can navigate websites and report on their content.

This agent uses Playwright to interact with web pages, allowing it to:
- Visit URLs provided by the user
- Click on links and buttons
- Navigate through multiple pages
- Report back the actions taken and content found

Example usage:
- "Please visit https://example.com and tell me what you find"
- "Can you check the latest news on example-news-site.com?"
- "I need information from example.org, please browse their about page"
"""
