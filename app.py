from flask import Flask, request, render_template_string, Response
import pandas as pd
import io
import re

# Assume whatsapp_parser.py and mesh_client.py are in the same directory
# and have the necessary functions:
# - whatsapp_parser.parse_whatsapp_chat(text) -> returns list of message dicts
# - mesh_client.extract_promises(messages) -> returns list of dicts with 'sender', 'promise/commitment', 'deadline', 'message'
from whatsapp_parser import parse_whatsapp_chat
from mesh_client import extract_insights as extract_promises

app = Flask(__name__)

# Basic HTML structure with Tailwind CSS via CDN
HTML_TEMPLATE = """
<!doctype html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="https://cdn.tailwindcss.com"></script>
    <title>WhatsApp Promise Extractor</title>
</head>
<body class="bg-gray-100 p-4">
    <h1 class="text-3xl font-bold mb-6 text-center text-gray-800">WhatsApp Promise & Commitment Extractor</h1>

    <div class="bg-white p-6 rounded-lg shadow-lg mb-6">
        <form id="upload-form" action="/" method="post" enctype="multipart/form-data" class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div class="col-span-1">
                <label for="chat_file" class="block text-sm font-medium text-gray-700">Upload WhatsApp Chat (.txt)</label>
                <input type="file" id="chat_file" name="chat_file" accept=".txt" class="mt-1 block w-full text-sm text-gray-900 border border-gray-300 rounded-lg cursor-pointer bg-gray-50 focus:outline-none focus:ring-blue-500 focus:border-blue-500">
            </div>
            <div class="col-span-1 flex items-end">
                <button type="button" onclick="loadTextFromInput()" class="w-full py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500">
                    Use Pasted Text
                </button>
            </div>
            <div class="col-span-2">
                <label for="paste_text" class="block text-sm font-medium text-gray-700">Or Paste WhatsApp Chat Here</label>
                <textarea id="paste_text" name="paste_text" rows="10" class="mt-1 block w-full p-3 border border-gray-300 rounded-lg shadow-sm focus:ring-blue-500 focus:border-blue-500"></textarea>
            </div>
            <div class="col-span-2 text-right">
                <button type="submit" class="py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500">
                    Extract Promises
                </button>
            </div>
        </form>
    </div>

    <div id="loading-indicator" class="hidden fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full flex items-center justify-center">
        <div class="p-4 bg-white rounded-lg shadow-xl flex items-center space-x-2">
            <svg class="animate-spin h-6 w-6 text-blue-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V2.5a1.5 1.5 0 00-3 0V4a8 8 0 018 8H12z"></path>
            </svg>
            <span class="text-lg font-medium text-gray-800">Processing...</span>
        </div>
    </div>

    {% if error %}
        <div class="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded relative mb-6" role="alert">
            <strong class="font-bold">Error:</strong>
            <span class="block sm:inline">{{ error }}</span>
        </div>
    {% endif %}

    {% if results %}
        <div class="bg-white p-6 rounded-lg shadow-lg">
            <div class="flex justify-end mb-4">
                <form action="/export_csv" method="post">
                    <button type="submit" class="py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500">
                        Export to CSV
                    </button>
                </form>
            </div>
            <div class="overflow-x-auto">
                <table class="min-w-full divide-y divide-gray-200">
                    <thead class="bg-gray-50">
                        <tr>
                            <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Sender</th>
                            <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Promise/Commitment</th>
                            <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Deadline</th>
                            <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Original Message</th>
                        </tr>
                    </thead>
                    <tbody class="bg-white divide-y divide-gray-200">
                        {% for row in results %}
                        <tr>
                            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">{{ row.sender }}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{{ row.promise_commitment }}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{{ row.deadline }}</td>
                            <td class="px-6 py-4 text-sm text-gray-500">{{ row.message }}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    {% endif %}

    <script>
        function loadTextFromInput() {
            const pasteBox = document.getElementById('paste_text');
            const fileInput = document.getElementById('chat_file');

            // Clear file input if text is being pasted
            if (pasteBox.value.trim() !== '') {
                fileInput.value = '';
            }
        }

        document.getElementById('upload-form').addEventListener('submit', function() {
            document.getElementById('loading-indicator').classList.remove('hidden');
        });
    </script>
</body>
</html>
"""

# Regex to identify if the text looks like a WhatsApp chat export
# Looks for lines starting with a date/time pattern, followed by a sender
WHATSAPP_REGEX = re.compile(r'^\d{1,2}/\d{1,2}/\d{2,4},\s\d{1,2}:\d{2}\s-\s')

def is_likely_whatsapp_chat(text):
    # Check if there are at least a few lines that match the pattern
    lines = text.splitlines()
    if len(lines) < 5:
        return False
    
    match_count = 0
    for line in lines[:20]: # Check first 20 lines for efficiency
        if WHATSAPP_REGEX.match(line):
            match_count += 1
    return match_count >= 3 # Require at least 3 matches in the first 20 lines

@app.route('/', methods=['GET', 'POST'])
def index():
    results = None
    error = None
    if request.method == 'POST':
        chat_text = None
        if 'chat_file' in request.files:
            file = request.files['chat_file']
            if file and file.filename.endswith('.txt'):
                chat_text = file.read().decode('utf-8')
        if not chat_text and 'paste_text' in request.form:
            chat_text = request.form['paste_text']

        if not chat_text:
            error = "No chat data provided. Please upload a file or paste text."
        elif not is_likely_whatsapp_chat(chat_text):
            error = "The provided text does not appear to be a valid WhatsApp chat export. Please check the format."
        else:
            try:
                messages = parse_whatsapp_chat(chat_text)
                if not messages:
                    error = "Could not parse any messages from the provided text. Ensure it's a standard WhatsApp export."
                else:
                    extracted_data = extract_promises(messages)
                    if not extracted_data:
                        error = "No promises or commitments were extracted from the messages."
                    else:
                        # Prepare data for table and CSV
                        processed_results = []
                        for item in extracted_data:
                            processed_results.append({
                                'sender': item.get('sender', 'N/A'),
                                'promise_commitment': item.get('promise/commitment', 'N/A'),
                                'deadline': item.get('deadline', 'N/A'),
                                'message': item.get('message', 'N/A')
                            })
                        results = processed_results
                        # Store results in session or pass via hidden form field for export
                        # For simplicity here, we'll just re-render with results
                        # A more robust solution would use Flask's session
                        app.config['LAST_RESULTS'] = results # Not ideal for production, use sessions
            except Exception as e:
                error = f"An error occurred during processing: {str(e)}"

    return render_template_string(HTML_TEMPLATE, results=results, error=error)

@app.route('/export_csv', methods=['POST'])
def export_csv():
    # Retrieve results from app.config['LAST_RESULTS'] - assumes single user or server restart won't interfere
    # In a real app, use Flask-Session to store this per user.
    results_data = app.config.get('LAST_RESULTS')

    if not results_data:
        return Response("No results to export. Please process a chat first.", status=400)

    df = pd.DataFrame(results_data)
    
    output = io.StringIO()
    df.to_csv(output, index=False)
    output.seek(0)

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={"Content-disposition": "attachment; filename=whatsapp_promises.csv"}
    )

if __name__ == '__main__':
    # To run:
    # 1. Make sure you have whatsapp_parser.py and mesh_client.py in the same directory.
    # 2. Create a virtual environment: python -m venv venv
    # 3. Activate it:
    #    - Windows: venv\\Scripts\\activate
    #    - macOS/Linux: source venv/bin/activate
    # 4. Install dependencies: pip install -r requirements.txt
    # 5. Add your .env file with OPENAI_API_KEY
    # 6. Run the app: python app.py
    # Access at: http://127.0.0.1:5000 (or the port Flask chooses)
    
    # Initialize a placeholder for results for the export functionality
    app.config['LAST_RESULTS'] = [] 
    
    app.run(debug=True)
