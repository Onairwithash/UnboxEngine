# Project Brief: The Elegant AI Product Researcher (LM Studio & Vision AI Edition)

## 1. Project Vision

Our mission is to build a highly elegant and intelligent web application that redefines the product research experience. Users will state their needs in natural language, and a sophisticated team of backend AI agents will perform human-like research. The system will **exclusively use LM Studio for local LLM inference** and **built-in vision-based web scraping** for all external product and review data. The results will be presented in a beautiful, dynamic, and interactive user interface.

---

## 2. Core User Story & UX Flow

1.  **The Landing Page:** A user arrives at a clean, minimalist page with a single, inviting text prompt box: "What are you looking for today?"
2.  **The Query:** A user types: `"I need a quiet, reliable coffee grinder for espresso that costs less than $200."`
3.  **The Animation:** Upon submission, the prompt box animates, shrinking to a smaller search bar at the top of the page.
4.  **The Process:** A subtle loading animation appears with status text: "Analyzing request with local LLM...", "Searching multiple e-commerce sites...", "Analyzing product pages with Vision AI...".
5.  **The Reveal:** Dynamic, elegant "tiles" representing each product appear, displaying key metrics visually.
6.  **The Interaction:** Tiles show a product image, name, price, and graphical metrics (e.g., a bar for "Noise Level"). A comparison chart visually contrasts the top products.

---

## 3. High-Level Architecture

### Frontend
*   **Framework:** **React 18** with TypeScript for modern, type-safe development.
*   **Libraries:** **Framer Motion** for animations, **Recharts** for data visualization, **Zustand** for state management.
*   **Styling:** **Tailwind CSS** for utility-first styling with professional design system.
*   **Communication:** Built-in `fetch` API client for backend communication.

### Backend
*   **Framework:** Python with **FastAPI**.
*   **Primary Endpoint:** `POST /research` which takes a user query and returns a structured JSON object.
*   **Core Technology - LLM:** All AI agent logic and language processing will be powered by a local **LM Studio server**. The application must be configured to call the local OpenAI-compatible endpoint provided by LM Studio (e.g., `http://localhost:1234/v1`).
*   **Core Technology - Product Data:** All external product searches, image retrieval, and review collection will be handled by **built-in vision-based web scraping** using Selenium WebDriver and LM Studio Vision AI. Currently **focused on Amazon only** for optimal performance and reliability.
*   **Runtime AI Agent System:**
    1.  **OrchestratorAgent:** Deconstructs the user query using the LM Studio LLM and generates optimal search keywords.
    2.  **ResearchAgent:** Uses the **Enhanced Vision Scraper** tool to search Amazon with advanced human-like behavior simulation and anti-detection techniques.
    3.  **AnalysisAgent:** Synthesizes the scraped product data using the LM Studio LLM.
    4.  **UIAgent:** Formats the final analysis into JSON using the LM Studio LLM.

---

## 4. The API Contract: Backend to Frontend

The `/research` endpoint must return a predictable JSON object. This structure is critical for the frontend.

```json
{
  "request_summary": {
    "product_type": "Coffee Grinder",
    "budget": 200,
    "key_attributes": ["quiet", "reliable", "espresso"]
  },
  "overall_recommendation": {
    "product_id": "prod_bdf8",
    "summary_text": "The Baratza Encore ESP is the best overall choice based on vision AI analysis."
  },
  "products": [
    {
      "id": "prod_bdf8",
      "name": "Baratza Encore ESP",
      "price": "$199.95",
      "image_url": "https://amazon.com/.../baratza.jpg",
      "purchase_link": "https://amazon.com/.../link-to-buy",
      "source_site": "amazon",
      "pros": ["Excellent grind consistency", "Proven long-term reliability"],
      "cons": ["Louder than some competitors", "Basic design"],
      "key_metrics": [
        {"label": "Reliability Score", "value": 92, "unit": "%", "visualization": "percentage_tile"},
        {"label": "Noise Level", "value": 75, "unit": "dB", "visualization": "bar_graph"}
      ]
    }
  ],
  "visualization_hints": [
    {
      "chart_id": "noise_comparison",
      "chart_type": "bar",
      "title": "Noise Level (dB)",
      "data": {
        "labels": ["Baratza Encore ESP"],
        "datasets": [{
          "label": "Lower is Quieter",
          "data": [75]
        }]
      }
    }
  ]
}
```

---

## 5. Enhanced Vision-Based Web Scraping Architecture

### Core Technology Stack
*   **Selenium WebDriver:** Browser automation with advanced stealth capabilities
*   **LM Studio Vision AI:** Local screenshot analysis and data extraction
*   **Chrome Headless:** Enhanced browser engine with comprehensive anti-detection
*   **PIL (Pillow):** Image processing and screenshot handling
*   **Screenshot Debugging:** Automatic screenshot saving for debugging and validation

### Amazon-Focused Scraping Strategy
1.  **Amazon-Only Focus:** Optimized specifically for Amazon.com product searches
2.  **Enhanced Human Simulation:** Realistic typing patterns, mouse movements, scroll behavior
3.  **Advanced Anti-Detection:** Multiple user-agent rotation, stealth browser configuration
4.  **Screenshot Debugging:** All searches automatically save screenshots with timestamps
5.  **Vision Analysis:** Screenshots processed by local LM Studio for product extraction
6.  **Structured Data:** Clean JSON output with proper price formatting and product details
7.  **Error Handling:** Comprehensive fallbacks with detailed debugging information

### Advanced Anti-Detection Measures
*   **Stealth Browser Configuration:** Disabled automation flags, custom CDP commands
*   **Dynamic User-Agent Rotation:** Multiple realistic browser fingerprints
*   **Human-Like Interactions:** Variable typing speed, realistic mouse movements
*   **Enhanced Scrolling:** Smart scroll patterns with reading pauses
*   **Request Rate Limiting:** Respectful delays between actions (1-3 seconds)
*   **Homepage Navigation:** Human-like flow starting from Amazon homepage
*   **Popup Handling:** Automatic location and cookie popup management

### Screenshot & Debugging Features
*   **Automatic Screenshot Capture:** Every search saves timestamped screenshots
*   **Debug File Storage:** Screenshots and results saved to `/app/screenshots/`
*   **JSON Result Logging:** Complete extraction results saved for analysis
*   **Error Screenshot Capture:** Failed searches also capture screenshots for debugging
*   **Filename Convention:** `amazon_{query}_{timestamp}.png` for easy identification

---

## 6. Phased Development Plan

**Phase 1: Project Setup & Core Configuration**
1.  **`@SystemArchitectAgent`**: Update the directory structure for vision scraping.
2.  **`@BackendExpertAgent`**: Update `requirements.txt` with `selenium`, `pillow`, `webdriver-manager`, and `fastapi`, `uvicorn`, `pydantic`, `python-dotenv`, `requests`, and the OpenAI library (`openai`).
3.  **`@BackendExpertAgent`**: Update the `config.py` and `.env` files. The `.env` file **must** have placeholders for `LM_STUDIO_API_BASE_URL` and `GEMMA_VISION_API_URL`.
4.  **`@BackendExpertAgent`**: Set up a basic FastAPI server in `app/main.py` with a `/health` check and a mock `/research` endpoint.

**Phase 2: Implementing Local LLM and Vision Scraper**
1.  **`@AIAgentDeveloper`**: Implement the **Vision Scraper** in `tools/vision_scraper.py`. It must use Selenium for navigation and Gemma Vision AI for data extraction.
2.  **`@AIAgentDeveloper`**: Update the dedicated client in `agents/local_llm_client.py`. This module will configure the OpenAI client to point to the `LM_STUDIO_API_BASE_URL` from the `.env` file.
3.  **`@AIAgentDeveloper`**: Update the Python files for the runtime agents to use the vision scraper instead of external APIs.

**Phase 3: React Frontend Implementation**
1.  **`@FrontendExpertAgent`**: Complete React 18 frontend with TypeScript, Tailwind CSS, and Framer Motion.
2.  **`@FrontendExpertAgent`**: Professional search box to chatbox animation with progressive product loading.
3.  **`@FrontendExpertAgent`**: Real-time loading indicators showing Amazon scraping and vision analysis progress.

**Phase 4: Full End-to-End Integration**
1.  **`@BackendExpertAgent` & `@AIAgentDeveloper`**: Fully implement the agent chain in the `/research` endpoint. The flow is: `API -> Orchestrator -> Research (Vision Scraper) -> Analysis (LM Studio) -> UI (LM Studio) -> API Response`.
2.  **`@FrontendExpertAgent`**: Update `main.js` to make a live `fetch` call to `POST /research` and render the dynamic response.
3.  **`@FrontendExpertAgent`**: Implement the GSAP animations and Chart.js visualizations.

**Phase 5: Testing and Optimization**
1.  **`@TestAndDebugAgent`**: Write `pytest` unit tests for the `vision_scraper.py` tool. Mock the browser interactions.
2.  **`@TestAndDebugAgent`**: Write an integration test for the `/research` endpoint that verifies the end-to-end flow works correctly with a test query.
3.  **Performance Optimization:** Implement concurrent scraping and caching strategies.

---

## 7. Technical Specifications

### Dependencies
```
fastapi>=0.104.1
uvicorn>=0.24.0
pydantic>=2.5.0
python-dotenv>=1.0.0
requests>=2.31.0
openai>=1.3.0
selenium>=4.15.0
Pillow>=10.1.0
webdriver-manager>=4.0.1
```

### Environment Variables
```
LM_STUDIO_API_BASE_URL=http://localhost:1234/v1
GEMMA_VISION_API_URL=http://localhost:1234/v1
CHROME_DRIVER_PATH=/path/to/chromedriver
SCRAPING_HEADLESS=true
SCRAPING_DELAY_MIN=1.0
SCRAPING_DELAY_MAX=3.0
VITE_API_URL=http://localhost:8001
```

### Current Implementation Status
✅ **Vision Scraping:** Enhanced Amazon scraper with anti-detection and screenshot debugging  
✅ **React Frontend:** Complete modern UI with animations and professional design  
✅ **Docker Deployment:** Separate development and production environments  
✅ **Screenshot Debugging:** Automatic capture and storage of all scraping attempts  
✅ **JSON Parsing:** Robust extraction of product data from vision AI responses  
✅ **Human Simulation:** Advanced typing, scrolling, and navigation patterns  

### Testing & Validation
*   **Test Script:** `test_scraper.py` for validating Amazon scraping functionality
*   **Screenshot Storage:** `/app/screenshots/` directory with timestamped captures
*   **Result Logging:** JSON files with complete extraction results for analysis
*   **Docker Integration:** All testing performed within containerized environment

### Docker Support
*   **Development Environment:** React hot-reload + FastAPI auto-restart on port 3000/8001
*   **Production Environment:** Nginx + optimized FastAPI on port 3000/8000  
*   **Chrome Integration:** Selenium standalone Chrome container with shared network
*   **Volume Mounts:** Screenshot storage and source code mounting for development
*   **Anti-Detection Setup:** Advanced Chrome configuration with stealth capabilities
*   **Startup Scripts:** `start-dev.bat` and `start-prod.bat` for easy deployment

---

# Important Instruction Reminders
Do what has been asked; nothing more, nothing less.
NEVER create files unless they're absolutely necessary for achieving your goal.
ALWAYS prefer editing an existing file to creating a new one.
NEVER proactively create documentation files (*.md) or README files. Only create documentation files if explicitly requested by the User.