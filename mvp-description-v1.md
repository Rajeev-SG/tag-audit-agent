Official documentation and implementation examples for the Google Agent Development Kit (ADK), Gemini 2.0 API, and Playwright and step-by-step instructions to build a local MVP of a web browsing agent that uses a chat UI (from ADK) to input a URL, navigate the site via Playwright, and report the user journey back.

# Building an MVP with Google ADK, Gemini 2.0 API, and Playwright

## Introduction

In this guide, we will walk through creating a local **AI agent MVP** that combines Google’s Agent Development Kit (ADK), the Gemini 2.0 API, and Playwright for browser automation. The goal is an agent that accepts a user-provided URL via a chat UI, uses a headless browser to simulate a user journey (clicking links and buttons on the page), and then summarizes the navigation path and actions taken. We will cover:

* **Google ADK** – setting up a chat interface and adding custom tool functions.
* **Gemini 2.0 API** – accessing Google’s latest LLM (Gemini 2.0) via AI Studio API keys for local use.
* **Playwright & MCP** – using Playwright for headless browser automation, and understanding Model-Controlled Playwright (MCP) for AI-driven browsing.
* **Integration Guide** – step-by-step instructions on tying ADK, Gemini, and Playwright together in a Python project (setup, dependencies, file structure, and example code).

By the end, you will have a **local Python application** where you can chat with an AI agent, give it a URL, and have it navigate that website headlessly and report what it did. Let’s dive in.

## Google Agent Development Kit (ADK) Overview

Google’s **Agent Development Kit (ADK)** is an open-source framework for building AI agents equipped with tools. ADK provides a structured way to create agents (powered by LLMs like Gemini) that can perform actions via tools – Python functions, external APIs, even other agents. It comes with a developer-friendly CLI and a built-in web **chat UI** for testing agents in real-time.

**Setting Up ADK:** To start, install the ADK Python package in your environment:

```bash
pip install google-adk
```

Ensure you have Python 3.10+ for compatibility. ADK is designed to work locally; you don’t need a server to test your agent. After installing, you can create your first agent project.

**Project Structure:** ADK expects a specific project layout for agents. For example, a basic agent project might look like:

```
project_folder/
    my_agent/
        __init__.py
        agent.py
        .env
```

This structure is similar to the official quickstart example (where `my_agent` is a package directory for your agent). In our guide, we’ll create a directory (e.g. `browse_agent/`) containing an `agent.py` (agent definition), an `__init__.py`, and a `.env` file for config.

**Creating an Agent:** In `agent.py`, you define a **root agent** (ADK uses a global `root_agent` object) with a model, some instructions, and any tools. For instance, an agent that can tell time or weather might be defined as:

```python
from google.adk.agents import Agent

def get_weather(city: str) -> dict:
    """Get current weather for the specified city."""
    # ... (implementation) ...
    return {"status": "success", "report": "Sunny in New York, 25°C."}

def get_time(city: str) -> dict:
    """Get current local time in the specified city."""
    # ... (implementation) ...
    return {"status": "success", "report": "The time in New York is 3:45 PM."}

root_agent = Agent(
    name="weather_time_agent",
    model="gemini-2.0-flash",
    description="Agent that provides weather and time information for cities.",
    instruction="You help users with time and weather info for various cities.",
    tools=[get_weather, get_time]
)
```

As shown above, you can add Python functions directly to the agent’s `tools` list – ADK will automatically wrap them as tools the LLM can call. Each tool’s **docstring** serves as its description to the agent, so be clear about what it does and its parameters. By default, the **preferred return type** for tools in ADK is a `dict` (e.g. with keys like `"status"` and results) to give the model structured information. (If you return another type, ADK will wrap it in a dict with a `"result"` key.)

**Running the ADK Chat UI:** Once your agent is defined, you can launch ADK’s developer chat interface. From the parent directory of your agent package, run:

```bash
adk web
```

This starts a local FastAPI server and opens a Web UI (typically at `http://localhost:8000`). Open that URL in your browser, and you’ll see a chat interface. Use the dropdown to select your agent (e.g. `"weather_time_agent"` or whatever name you gave). You can then chat with the agent in real time. The UI also provides an “Events” panel to inspect tool usage (function calls and responses) step-by-step.

&#x20;*Example of the ADK web chat UI. The left panel shows the conversation events (including tool calls), and the right side is the chat between user and agent.*

For example, if you ask *“What is the time in New York?”*, the agent’s LLM will decide to invoke the `get_time` tool. In the UI, you’ll see an event like `functionCall:get_time` followed by `functionResponse:get_time`, and then the agent’s answer containing the tool’s result. This real-time trace is invaluable for debugging tool integrations.

*(ADK also supports a CLI-only chat: `adk run my_agent` runs the agent in your terminal, but the web UI is more visual and helpful for development.)*

**Integrating Custom Tools:** One of ADK’s strengths is how easily you can extend agents with custom tools. Tools can be simple Python functions (as above) or more complex classes – anything that extends the agent’s capabilities beyond the base LLM. For best results, follow ADK’s best practices for tools: include clear docstrings describing the tool’s purpose and outputs, use meaningful return values, and handle errors gracefully (e.g. return `{"status": "error", "error_message": "..."} on failure):contentReference[oaicite:14]{index=14}:contentReference[oaicite:15]{index=15}. The LLM will read your tool descriptions and decide when to use them. You can even hint in the agent’s `instruction\` that certain tools are available, but often a good function name and docstring are sufficient for the model to pick the right tool.

In our MVP, we will create a custom tool that uses Playwright to browse a webpage. We’ll add this tool to the agent so the Gemini model can call it when the user provides a URL or asks the agent to navigate a site.

## Gemini 2.0 API via Google AI Studio

Gemini 2.0 is Google’s latest generation LLM, offering advanced reasoning, coding, and multimodal capabilities. **Gemini 2.0 Flash** (the fast, cost-efficient variant) became generally available to developers via the Gemini API in late 2024. That means you can obtain API access to Gemini models through **Google AI Studio** (as well as through Vertex AI).

For this guide, we’ll assume you have access to the **Gemini 2.x API** via AI Studio and have an API key. (AI Studio is Google’s developer portal for generative AI – login at **aistudio.google.com** to create API keys and manage models.) Using Gemini via AI Studio is straightforward: you call a REST API or client library with your API key to get model completions. However, since we are using ADK, much of this is handled under the hood once configured.

**Obtaining API Keys:** In AI Studio, generate an API key for the Gemini API (if you haven’t already). This key is what you’ll use to authenticate local calls. In contrast to Vertex AI (which uses Google Cloud credentials and IAM permissions), AI Studio’s Gemini API uses simple API keys for auth.

**Configuring ADK for Gemini:** ADK can work with either Vertex AI or the direct AI Studio API. We’ll use the latter. In your agent’s `.env` file, set the following environment variables:

```bash
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_API_KEY=<YOUR_GEMINI_API_KEY>
```

This tells ADK to use the Gemini **API key** mode (AI Studio) instead of Vertex. According to the official docs, you should set `GOOGLE_GENAI_USE_VERTEXAI=FALSE` and provide your `GOOGLE_API_KEY` in the environment. With this setup, when your agent runs, ADK will use the API key to call the Gemini model (e.g. “gemini-2.0-flash”) behind the scenes.

**Choosing a Model:** In the agent code, we specified `model="gemini-2.0-flash"`. This is one of the available Gemini 2.0 models (Flash is optimized for speed and cost). Other options include “gemini-2.0-pro” (a more powerful model, if you have access) or “gemini-2.0-flash-lite” (even more cost-efficient). Make sure the model name you use matches one available to your API key. If using a model that requires special capabilities (e.g. the **Live** API for streaming or multimodal features), you might need a specific model ID (the ADK docs mention using the Live API model IDs for streaming audio – not needed for our use-case of text output).

For a local MVP, `gemini-2.0-flash` is a safe choice as it’s generally available and fast. Ensure your API key has access to it (AI Studio free tier may default to Flash with a context limit). There’s no additional installation needed for the Gemini client – ADK internally uses Google’s generative AI SDK to call the model once the env vars are set.

## Playwright and Model-Controlled Playwright (MCP)

**Playwright** is a powerful browser automation library from Microsoft that supports controlling Chromium, Firefox, and WebKit browsers via a consistent API. It’s typically used for end-to-end testing or web scraping. We will use Playwright in **headless** mode (running the browser in the background with no GUI) to automate clicking links and buttons on a webpage.

**Installation and Setup:** To use Playwright in Python, install the `playwright` package and then install the browser binaries:

```bash
pip install playwright
playwright install
```

The first command installs the Python API, and the second downloads browser engines (Chrome/Chromium, etc.) for Playwright to control. By default, Playwright can run headless on all platforms (no visible window), which is ideal for server or background tasks.

**Basic Usage Example:** Here’s a quick example of using Playwright in Python:

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)  # Launch headless Chrome/Chromium
    page = browser.new_page()
    page.goto("https://example.com")
    print(page.title())  # e.g., prints "Example Domain"
    page.locator("text=More information").click()  # click a link by visible text
    print(page.url)  # new URL after clicking
    browser.close()
```

In this snippet, we launch a Chromium browser in headless mode (no browser UI), navigate to a URL, and perform actions like clicking a link. Playwright’s API is high-level: it auto-waits for elements to be ready and provides convenient selectors. For instance, `page.locator("text=More information").click()` finds an element with the given text and clicks it. Clicking a link or button can trigger a navigation – after the click, `page.url` shows the new page URL. Playwright will wait for the navigation to complete before moving on, making it easy to script multi-page flows.

**Finding Elements (Links and CTAs):** You can locate elements in many ways. In the example above, we used a text selector. You could also use roles (e.g. `page.get_by_role("button", name="Submit")` to find a button with accessible name “Submit”), CSS selectors (`page.locator("a.my-link")`), etc. For a generic “click the first link”, you might do:

```python
first_link = page.query_selector("a")
first_link.click()
```

Likewise for a first button: `page.query_selector("button").click()`. In our use-case, we can programmatically decide what to click (e.g., click the first hyperlink, then maybe a primary button on the next page). The Playwright API provides **page objects** that we can interact with sequentially.

**Headless Mode:** In the code we set `headless=True` when launching the browser. This is the default behavior in many contexts (so you might omit it), but we set it explicitly to emphasize we don’t want a visible browser window. Headless mode is useful for automation on servers or within tools – it runs faster and without any GUI. If you set `headless=False` during development, you can see the browser actions for debugging (a window will appear and you can watch the clicks happen).

**Model-Controlled Playwright (MCP):** Now, an interesting recent development is the **Model Context Protocol (MCP)** integration for Playwright. *Playwright MCP* is essentially a server that allows an LLM (like Gemini or GPT-4) to control the browser by describing actions, without needing the LLM to “see” the raw webpage pixels. Instead, the MCP server uses the browser’s **accessibility tree** (a structured representation of the page’s DOM and UI elements) to let the model navigate in a text-driven way.

In simpler terms, Playwright MCP is a bridge between an AI agent and the web: the agent can query for page structure, choose an element (link/button) by description, and instruct the browser to click it – all through an API. This is done without sending screenshots; it’s faster and more deterministic because it relies on the semantic structure of the page. Microsoft provides an open-source MCP server for Playwright (available as `@playwright/mcp` on npm). One can run this server (e.g. via `npx @playwright/mcp@latest --headless`) and then connect an LLM client that speaks the MCP protocol to it.

For our MVP, using MCP directly is optional – it’s a more advanced approach where the Gemini model itself could drive the browser by deciding on actions. ADK does support MCP tools (so an agent could consume an MCP server as a tool, or expose tools via MCP). However, to keep things straightforward, we will implement the browsing logic in a Python function (tool) ourselves. Essentially, we’ll script a simple “browse this page” routine with Playwright, and let the agent call that function. This approach is easier for an MVP because we can predetermine how we navigate (e.g., always click the first link or a specific CTA) rather than having the model parse the page in detail.

*For completeness:* **Playwright MCP** shines in scenarios where you want the AI to flexibly explore a page (it can ask the MCP server “list interactive elements” and then decide which to click based on their labels). If you want to experiment with that, you could run the Playwright MCP server and then create an ADK tool that connects to it, enabling the Gemini model to choose actions. (This would involve the MCP client API and is more complex, so we won’t detail it here.) Microsoft’s GitHub repo `microsoft/playwright-mcp` has more info, and there are tutorials on how MCP uses the accessibility snapshot for AI agents.

## Building the Local MVP (ADK + Gemini + Playwright)

Now that we’ve covered the components, let’s put them together. Our plan is to create an ADK agent with a custom tool that uses Playwright. The agent will use Gemini 2.0 as its brain, and when the user asks it to browse a URL, the agent will invoke our Playwright tool to perform the actions and then respond with what it did.

### Setup and Dependencies

1. **Python Environment:** Ensure you have Python 3.10+ installed. It’s recommended to create a virtual environment for the project. For example:

   ```bash
   python -m venv venv  
   source venv/bin/activate   # (On Windows use "venv\Scripts\activate.bat")
   ```

2. **Install Packages:** Install the required libraries:

   * **Google ADK:** `pip install google-adk`
   * **Playwright:** `pip install playwright` (and then run `playwright install` to fetch browser binaries).
   * **Dotenv (optional):** `pip install python-dotenv` if you want ADK to automatically load the `.env` file. (ADK will load environment vars from `.env` by default when using `adk run` or `adk web`, so this may not be strictly necessary, but it can help in standalone scripts.)
   * You do **not** need to install anything for Gemini specifically – the ADK package or its dependencies include the client to communicate with the Gemini API. Just ensure your environment variables for the API key are set (we’ll do that next).

3. **Obtain API Key:** As discussed, get your Gemini 2.0 API key from Google AI Studio. It should be a string of characters (often starting with `AI...`). **Keep this key safe** – treat it like a password. We will put it in a local `.env` file so it’s not hard-coded in our script.

### Project Structure

Create a project folder and the necessary files. For example, suppose our project is named “**webbrowse\_agent**”:

```
webbrowse_agent/
├── browse_agent/ 
│   ├── __init__.py
│   ├── agent.py
│   └── browse_tool.py   (optional, for organizing the tool code)
└── .env
```

Here, `browse_agent` is the package for our agent (you can name it freely, just avoid Python keywords). The `.env` at the root will contain configuration like the API key.

* **`browse_agent/__init__.py`:** This can just import the agent so ADK can discover it. For example:

  ```python
  from .agent import root_agent  
  ```

  Ensure the variable name `root_agent` is used (ADK looks for that by convention).

* **`.env`:** Add your configuration:

  ```ini
  GOOGLE_GENAI_USE_VERTEXAI=FALSE  
  GOOGLE_API_KEY=<your_api_key_here>  
  GOOGLE_CLOUD_PROJECT=<project_id_if_vertex_used>  
  GOOGLE_CLOUD_LOCATION=<location_if_vertex_used>  
  ```

  In our case with AI Studio keys, only the first two lines are needed (Vertex lines can be omitted or left as placeholders). The above matches the official guidance for using API keys. You can also specify the default model here if desired, but since we hard-code `"gemini-2.0-flash"` in code, it’s not necessary.

### Implementing the Agent and Playwright Tool

Now, open `browse_agent/agent.py` and define our agent. We’ll create a tool function `navigate_site(url: str) -> dict` that uses Playwright to open the URL and simulate a simple user journey. Then we’ll create the ADK agent using Gemini model and include this tool.

**Tool Implementation (`browse_tool.py` or directly in `agent.py`):**

```python
# browse_agent/agent.py (or you can split tools into browse_tool.py and import them)
from google.adk.agents import Agent
from playwright.sync_api import sync_playwright

def navigate_site(url: str) -> dict:
    """Visits the given URL and simulates a user navigating the page by clicking links or buttons.
    
    Args:
        url (str): The starting webpage URL to visit.
    Returns:
        dict: A dictionary with 'status' and a 'actions' summary of steps taken (or 'error_message').
    """
    try:
        steps = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            # Step 1: Go to the initial URL
            page.goto(url)
            steps.append(f"Opened {url}")
            # Step 2: Click the first link on the page, if any
            first_link = page.query_selector("a[href]")  # select first anchor with href
            if first_link:
                link_text = first_link.inner_text()[:30] or "link"
                first_link.click()
                page.wait_for_load_state("domcontentloaded")  # wait for navigation
                new_url = page.url
                steps.append(f"Clicked link \"{link_text}\" and navigated to {new_url}")
            # Step 3: Click the first button on the new page, if any
            first_button = page.query_selector("button")
            if first_button:
                btn_text = first_button.inner_text()[:30] or "button"
                first_button.click()
                page.wait_for_timeout(1000)  # small delay to simulate wait after click
                steps.append(f"Clicked button \"{btn_text}\" on page")
            # Close browser
            browser.close()
        return {"status": "success", "actions": " -> ".join(steps)}
    except Exception as e:
        return {"status": "error", "error_message": str(e)}
```

Let’s unpack this tool:

* We launch a Chromium browser in headless mode, open a new page, and `goto(url)` to load the user-provided URL. We log this action in the `steps` list.
* We then try to find the first link (`<a>` element) on the page. If found, we grab some of its text (up to 30 chars for readability) and click it. We wait for the navigation to complete (`wait_for_load_state("domcontentloaded")` ensures the new page’s DOM is loaded). We record this navigation in the steps.
* Next, we look for a `<button>` on the new page and if found, click it. (This simulates clicking a call-to-action button.) We wait a moment (`wait_for_timeout`) just to allow any dynamic action to occur. We log this as well.
* Finally, we close the browser and return a dict with `"status": "success"` and an `"actions"` string that joins all steps with arrows (`->`). If at any point an exception occurs (e.g., page timeout or invalid URL), we catch it and return a dict with `"status": "error"` and the error message.

This is a simple scripted journey – first link, then first button. In a real scenario, you might make this smarter or parameterize what to click, but for an MVP it gives a deterministic sequence. We also limit text lengths when logging actions to keep the summary concise.

**Agent Definition:** Now we integrate this tool into the agent:

```python
# Continuing in browse_agent/agent.py
root_agent = Agent(
    name="browse_agent",
    model="gemini-2.0-flash",
    description="Agent that can browse a website and report the actions taken.",
    instruction=(
        "You are a web-browsing assistant. The user provides a URL, and you can visit the page and click around using the navigate_site tool. "
        "After using the tool, summarize the path you took in a friendly sentence."
    ),
    tools=[navigate_site]
)
```

Key points: we set the model to Gemini Flash, give a brief description, and importantly in the `instruction` we hint at how to use the tool. We explicitly mention the `navigate_site` tool so the model knows it exists. (ADK will also supply the function’s docstring to the model, which says it “simulates a user navigating the page by clicking links or buttons.”) The instruction tells the agent to **summarize the path after using the tool**, to ensure the final answer is user-friendly.

Including the tool is as simple as listing it in `tools=[...]` when constructing the Agent. ADK will handle formatting the function call and passing the arguments when the model decides to invoke it. The function’s return (our dict of actions) will be fed back to the model, and then the model will produce the final answer to the user.

### Running and Testing the Agent

With everything set up, it’s time to run our agent and see it in action.

1. **Start the ADK UI:** From your project root (where `.env` is), run:

   ```bash
   adk web
   ```

   This will start the local dev server. Open the printed URL in your browser (usually [http://localhost:8000](http://localhost:8000)). You should see the ADK chat interface. Select “browse\_agent” (or whatever name you gave in the Agent constructor) from the agent dropdown.

2. **Chat with the Agent:** Try giving a prompt with a URL. For example:

   * *User:* “Here’s a site: [https://example.com](https://example.com). Please check it out and let me know what you find.”
     The agent (Gemini 2.0) will see this prompt and, based on our instruction and tools, it should decide to use the `navigate_site` function. In the Events panel, you’ll see something like `functionCall:navigate_site` with the URL as the argument. The tool will run Playwright in the background to open example.com, click the first link (“More information”), navigate to the next page, etc. Once done, it returns the actions summary to the agent. Then the LLM continues and formulates a response to the user.
   * *Agent:* It might say something like, “I visited **example.com**, clicked the ‘More information’ link, and then clicked a button on the following page. I was able to navigate through those pages successfully.” (The exact wording depends on Gemini, but our instruction asked for a friendly summary, and the tool provided a structured log of steps in `actions`.)

   You can try other websites as well (stick to public, non-authentication pages). For example, give it a news article URL or a documentation page. The agent will launch the browser, click the first link on that page (which might be a navigation menu or another article), possibly click a button, and then summarize the journey.

3. **Review Events:** In the ADK UI’s “Events” sidebar, inspect the sequence:

   * A `text:` entry for your user message.
   * A `functionCall:navigate_site` event (with the URL).
   * A `functionResponse:navigate_site` event, showing the returned JSON (the `"actions"` string).
   * A `text:` entry for the agent’s final answer incorporating that info.

   You should see the steps from our tool in the function response, e.g., *"Opened [https://example.com](https://example.com) -> Clicked link 'More information' and navigated to [https://www.iana.org/domains/example](https://www.iana.org/domains/example)"*. The final answer likely paraphrases this. This confirms our agent successfully used the custom Playwright tool to browse the web and report the outcome.

4. **Troubleshooting:** If the agent does not appear in the dropdown, ensure you ran `adk web` in the correct folder (the parent of `browse_agent/`). If Playwright isn’t clicking as expected, make sure the page has an `<a>` or `<button>` – not all pages do (our simplistic tool doesn’t handle more complex cases). You can refine the tool logic as needed (e.g., search for a specific “main content” link or iterate through multiple links). Also, verify your `.env` is loaded – the Gemini API key must be correct or the model call will fail. ADK logs or the terminal may show errors if something is misconfigured (like auth issues or Playwright errors).

### File Structure Recap

To summarize, your project files should now be:

* **.env** – contains `GOOGLE_GENAI_USE_VERTEXAI=FALSE` and your `GOOGLE_API_KEY=...`.
* **browse\_agent/agent.py** – defines `navigate_site` tool and `root_agent` with the tool.
* **browse\_agent/**init**.py** – imports `root_agent`.
* *(Optional)* **browse\_agent/browse\_tool.py** – if you separated the tool function here, then import it in agent.py.

You can put additional helper functions or constants as needed. The above layout is sufficient for ADK to load the agent.

## Conclusion and Next Steps

We have built a functioning local MVP that connects **Google’s Gemini LLM** with **web-browsing actions**. Using ADK simplified the integration: we defined a custom tool in Python (leveraging Playwright for headless browsing) and ADK took care of the model interaction, function calling, and the chat interface. The **Gemini 2.0 API** (via AI Studio key) provided the intelligence to understand the user’s request and to summarize the results, while **Playwright** provided the ability to actually interact with web content in real time.

This framework can be extended in many ways. For example, you could add more sophisticated navigation logic (perhaps using MCP so the AI can decide *which* link to click based on link text), incorporate additional tools (like a search engine tool, or a parsing tool to extract info from the page), or integrate authentication if needed in the future. You could also deploy this agent beyond the local UI – ADK can package agents into FastAPI servers (`adk api_server`) or even containerize and deploy to Cloud Run, making it a reusable microservice.

For now, you have a basic but end-to-end working prototype: **a conversational agent that can browse the web**. This showcases the power of combining an LLM with tool use. When the user says “open this website and tell me what you find,” the agent actually does it – opening pages and clicking links – then communicates the experience back to the user. Happy experimenting with ADK, Gemini, and Playwright!

**Sources:**

* Google ADK official quickstart and docs
* Google Developers Blog – ADK introduction
* Google AI Studio / Gemini 2.0 announcements
* Playwright documentation and tutorials
* Microsoft Playwright MCP (Model Context Protocol) info
