# Web Browsing Agent with Google ADK and Playwright

This project implements a web browsing agent using Google's Agent Development Kit (ADK), Gemini 2.0 API, and Playwright for browser automation. The agent can visit websites, interact with them, and report back on its findings.

## Features

- **Chat Interface**: Interact with the agent through a web-based chat UI
- **Web Browsing**: Automatically navigate websites using Playwright
- **Smart Interactions**: Click links and buttons to explore content
- **Detailed Reporting**: Get a summary of the browsing session

## Prerequisites

- Python 3.10 or higher
- A Google Gemini 2.0 API key from [Google AI Studio](https://aistudio.google.com/)

## Installation

1. Clone this repository:
   ```bash
   git clone <repository-url>
   cd tag-audit-agent
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install the required packages:
   ```bash
   pip install -r requirements.txt
   playwright install
   ```

4. Create a `.env` file in the project root with your API key:
   ```
   GOOGLE_GENAI_USE_VERTEXAI=FALSE
   GOOGLE_API_KEY=your_api_key_here
   ```

## Usage

1. Start the ADK web interface:
   ```bash
   adk web
   ```

2. Open your browser to `http://localhost:8000`

3. Select the `web_browsing_agent` from the dropdown

4. Start chatting! Try something like:
   - "Please visit https://example.com and tell me what you find"
   - "Can you check the latest news on example-news-site.com?"

## Project Structure

- `browse_agent/`: Main package containing the agent implementation
  - `__init__.py`: Makes the package importable
  - `agent.py`: Defines the ADK agent and its configuration
  - `browse_tool.py`: Contains the Playwright-based web browsing functionality
- `.env`: Configuration file for environment variables
- `requirements.txt`: Python dependencies

## License

This project is licensed under the MIT License - see the LICENSE file for details.
