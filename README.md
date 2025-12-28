# Database Talker Chatbot

## Introduction

The Database Talker Chatbot is a powerful and intuitive tool that allows you to interact with a company database using natural language. Ask questions in plain English, and the chatbot will translate your query into SQL, retrieve the information, and present it back to you with a clear explanation. This project aims to bridge the gap between complex database queries and the need for quick, accessible data insights, making data analysis available to both technical and non-technical users.

## Features

- **Natural Language Queries:** Ask questions like "How many active employees are in the engineering department?" or "What were the total sales last month?".
- **SQL Generation:** Automatically converts your questions into efficient and accurate SQL queries.
- **Data Display:** Shows the results of the query in a clean, tabular format.
- **Query Explanation:** Provides a natural language explanation of the query results, helping you understand the data.
- **Database Schema Viewer:** Allows you to inspect the database schema to see the available tables and columns.
- **Interactive UI:** A user-friendly web interface built with Streamlit.

## Installation

To get started with the Database Talker Chatbot, follow these steps:

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Craslar/database-talker-chatbot.git
   cd database-talker-chatbot
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows, use `venv\Scripts\activate`
   ```

3. **Install the dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up your environment variables:**
   - Create a file named `.env` in the root of the project.
   - Add your Google API key to the `.env` file:
     ```
     GOOGLE_API_KEY="your_google_api_key"
     ```

## Usage

1. **Run the Streamlit application:**
   ```bash
   streamlit run app.py
   ```

2. **Open the application in your browser:**
   - The application will typically be available at `http://localhost:8501`.

3. **Ask a question:**
   - Use the text input field to ask a question about the database. For example:
     - "Show me all active employees"
     - "What is the total sales amount?"
     - "How many users made purchases?"
   - Click the "Get Answer" button.

4. **View the results:**
   - The chatbot will display the answer to your question, along with the generated SQL query and the raw data from the database.

## Database Schema

The chatbot operates on a SQLite database named `company.db` with the following tables:

- **employees**: Contains employee information.
- **users**: Stores user data.
- **products**: Contains product details.
- **purchases**: Records purchase transactions.

You can view the full schema within the application's "Show Database Schema" expander.

## Contributing

Contributions are welcome! If you have ideas for new features, bug fixes, or improvements, please follow these steps:

1. **Fork the repository.**
2. **Create a new branch:** `git checkout -b feature/your-feature-name`
3. **Make your changes and commit them:** `git commit -m 'Add some feature'`
4. **Push to the branch:** `git push origin feature/your-feature-name`
5. **Open a pull request.**

Please ensure your code adheres to the project's coding standards and includes tests where applicable.

## License

This project is licensed under the MIT License. See the `LICENSE` file for more details.

## Contact

For support or inquiries, please open an issue on the GitHub repository.
