# WhatsApp Promise Extractor

This application allows you to upload a WhatsApp chat export (.txt file) or paste the chat text directly, and it will extract potential promises or commitments along with their deadlines and the original message.

## Features

-   **Input**: Accepts WhatsApp chat exports via file upload or direct text pasting.
-   **Extraction**: Uses `whatsapp_parser.py` to parse chat messages and `mesh_client.py` to extract promises/commitments and deadlines.
-   **Display**: Shows extracted data in a clean, sortable table.
-   **Error Handling**: Provides clear messages for invalid input or processing errors.
-   **Loading Indicator**: Shows a visual cue while data is being processed.
-   **CSV Export**: Allows exporting the extracted results to a CSV file.
-   **Styling**: Basic styling applied using Tailwind CSS via CDN for a clean user interface.

## Setup

1.  **Clone the repository (if applicable)**:
    ```bash
    git clone <your-repository-url>
    cd whatsapp-promise-extractor
    ```

2.  **Create a virtual environment**:
    ```bash
    python -m venv venv
    ```

3.  **Activate the virtual environment**:
    *   **Windows**:
        ```bash
        venv\\Scripts\\activate
        ```
    *   **macOS/Linux**:
        ```bash
        source venv/bin/activate
        ```

4.  **Install dependencies**:
    Create a `requirements.txt` file first (if not present) with the necessary packages. For this app, you'll likely need:
    ```
    Flask
    pandas
    # Add any other dependencies required by whatsapp_parser.py or mesh_client.py
    # e.g., openai if mesh_client uses it directly
    ```
    Then run:
    ```bash
    pip install -r requirements.txt
    ```
    *Note: If `whatsapp_parser.py` or `mesh_client.py` have their own dependencies, ensure they are also installed.*

5.  **Set up API Key**:
    Create a `.env` file in the root directory of the project and add your API key. For example, if `mesh_client.py` uses OpenAI:
    ```dotenv
    OPENAI_API_KEY=your_openai_api_key_here
    ```

6.  **Run the application**:
    ```bash
    python app.py
    ```

7.  **Access the app**:
    Open your web browser and navigate to `http://127.0.0.1:5000` (or the address provided by Flask).

## Usage

1.  On the webpage, you can either:
    *   Upload a `.txt` file containing your WhatsApp chat export.
    *   Paste the chat content directly into the text area.
2.  Click the "Extract Promises" button.
3.  A loading indicator will appear during processing.
4.  The extracted promises, commitments, deadlines, and original messages will be displayed in a table.
5.  You can export the results to a CSV file using the "Export to CSV" button.

## File Structure

-   `app.py`: The main Flask application file.
-   `whatsapp_parser.py`: (External) Parses WhatsApp chat text into a structured format.
-   `mesh_client.py`: (External) Contains the logic to extract promises/commitments from messages.
-   `templates/`: (Currently empty, but could hold HTML templates if not using `render_template_string`)
-   `requirements.txt`: Lists project dependencies.
-   `.env`: Stores environment variables like API keys.

## Development Notes

-   The `app.py` uses `render_template_string` for simplicity, embedding the HTML directly. For larger projects, consider using separate HTML files in a `templates` directory.
-   The CSV export functionality temporarily stores the last results in `app.config`. For a production environment or multi-user scenario, use Flask's session management.
-   Error handling and the loading indicator are implemented using basic JavaScript and Flask logic.
-   Tailwind CSS is included via CDN for styling.
-   Ensure `whatsapp_parser.py` and `mesh_client.py` are correctly implemented and available in the same directory or accessible via Python's path.
