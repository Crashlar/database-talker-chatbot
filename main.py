from dotenv import load_dotenv
load_dotenv()

import streamlit as st
import os
import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
import sqlite3
from langchain_community.utilities import SQLDatabase
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableBranch, RunnableLambda
import json
import re
import sys
import traceback
import threading

# SQL template for generating SQL queries
sql_template = """
You are a highly skilled SQL assistant working with a company database.  
Your role is to generate the most accurate, efficient, and well-structured SQL query based on the user's request.  

You have access to the following tables:

1. employees (
    employee_id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL,
    department TEXT NOT NULL,
    salary REAL NOT NULL,
    hired_at DATE NOT NULL,
    is_active INTEGER NOT NULL
)

2. users (
    user_id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP NOT NULL
)

3. products (
    product_id INTEGER PRIMARY KEY,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL,
    sku TEXT UNIQUE,
    is_active INTEGER NOT NULL
)

4. purchases (
    purchase_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    total_amount REAL NOT NULL,
    purchased_at TIMESTAMP NOT NULL,
    FOREIGN KEY(user_id) REFERENCES users(user_id),
    FOREIGN KEY(product_id) REFERENCES products(product_id)
)

### Detailed Instructions:
- Interpret the **user's natural language question** carefully and translate it into the most appropriate SQL query.  
- Always ensure the query is syntactically correct and optimized for readability and performance.  
- Use proper **JOINs** when data spans multiple tables.  
- Apply **WHERE filters** to narrow results according to the user's request.  
- Use **GROUP BY, ORDER BY, LIMIT, and aggregate functions** (COUNT, SUM, AVG, MAX, MIN) when needed.  
- Respect **data integrity**: only query columns that exist in the schema above.  
- If the question implies filtering by active records, use `is_active = 1`.  
- Format the query cleanly with indentation and line breaks for clarity.  
- Do not add explanations inside the SQL; only return the query itself.  

User question: {question}

SQL Query:
"""

# Explanation template for explaining results in English
explanation_template = """
You are a data analyst explaining SQL query results in simple English.

You have executed this SQL query:
{query}

The query returned these results:
{results}

Now, explain the results in a clear, concise manner:
- What data is being shown?
- What are the key findings or insights?
- Are there any trends or patterns visible?
- Keep it brief but informative.

Explanation:
"""

class SQLAssistant:
    def __init__(self, system_message, sql_template, explanation_template, db_path="company.db"):
        self.db_path = db_path
        self.sm = system_message
        self.sql_template = sql_template
        self.explanation_template = explanation_template
        
        # Initialize the LLM (this doesn't need database connection)
        self.model = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            temperature=0
        )
        
        self.parser = StrOutputParser()
        print(f"SQLAssistant initialized for {db_path} database")
        
    def get_connection(self):
        """Get a new thread-local database connection"""
        return sqlite3.connect(self.db_path, check_same_thread=False)
    
    def execute_sql(self, query):
        """Execute SQL query and return results as DataFrame"""
        conn = None
        try:
            # Create a new connection for this thread
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Execute query
            cursor.execute(query)
            
            # Fetch results
            results = cursor.fetchall()
            
            # Get column names
            if cursor.description:
                column_names = [description[0] for description in cursor.description]
            else:
                column_names = []
            
            # Convert to DataFrame
            if column_names:
                df = pd.DataFrame(results, columns=column_names)
            else:
                df = pd.DataFrame()
            
            return df, results
        
        except Exception as e:
            return None, f"Error executing query: {str(e)}"
        finally:
            # Always close the connection
            if conn:
                conn.close()
    
    def format_results_for_explanation(self, df, results):
        """Format results for explanation"""
        if df is None:
            return str(results)
        
        # Convert to a readable string format
        if len(df) > 10:  # If many rows, show summary
            summary = f"Total rows: {len(df)}\n"
            summary += "First 5 rows:\n"
            summary += df.head().to_string(index=False)
            return summary
        else:
            if not df.empty:
                return df.to_string(index=False)
            else:
                return "No data returned from query."
    
    def create_runnable_chain(self):
        """Create a runnable chain with branching"""
        
        def clean_sql(query: str) -> str:
            """Extracts SQL query from a markdown code block."""
            match = re.search(r"```(sql)?\s*(.*?)\s*```", query, re.DOTALL | re.IGNORECASE)
            if match:
                return match.group(2).strip()
            return query.strip()

        # Step 1: Generate SQL query from natural language
        sql_prompt = PromptTemplate(
            template=self.sql_template,
            input_variables=['question']
        )
        
        sql_chain = sql_prompt | self.model | self.parser | RunnableLambda(clean_sql)
        
        # Step 2: Execute SQL query
        def execute_query(input_dict):
            """Execute the SQL query and return results"""
            question = input_dict.get("question", "")
            generated_query = input_dict.get("generated_query", "")
            
            if not generated_query:
                # If no query generated, generate one
                generated_query = sql_chain.invoke({"question": question})
            
            # Execute the query
            df, results = self.execute_sql(generated_query)
            
            return {
                "question": question,
                "query": generated_query,
                "df": df,
                "raw_results": results,
                "formatted_results": self.format_results_for_explanation(df, results)
            }
        
        # Step 3: Explain results in English
        explanation_prompt = PromptTemplate(
            template=self.explanation_template,
            input_variables=['query', 'results']
        )
        
        explanation_chain = (
            explanation_prompt 
            | self.model 
            | self.parser
        )
        
        # Define branch based on whether we have valid results
        def branch_condition(input_dict):
            """Determine which branch to take based on results"""
            df = input_dict.get("df")
            raw_results = input_dict.get("raw_results")
            
            # Check if raw_results is an error message
            if isinstance(raw_results, str) and "Error" in raw_results:
                return "error"
            
            # If we have a DataFrame (successful query), take explanation branch
            if isinstance(df, pd.DataFrame):
                return "explain"
            # If error occurred, take error branch
            else:
                return "error"
        
        # Error handling chain
        def handle_error(input_dict):
            error_msg = input_dict.get("raw_results", "Unknown error")
            return {
                **input_dict,
                "explanation": f"Error occurred: {error_msg}\nPlease check your question or try a different query."
            }
        
        # Explanation chain
        def generate_explanation(input_dict):
            try:
                explanation = explanation_chain.invoke({
                    "query": input_dict["query"],
                    "results": input_dict["formatted_results"]
                })
                return {
                    **input_dict,
                    "explanation": explanation
                }
            except Exception as e:
                return {
                    **input_dict,
                    "explanation": f"Generated explanation error: {str(e)}"
                }
        
        # Create the full chain with branching
        full_chain = RunnablePassthrough.assign(
            generated_query=sql_chain
        ) | RunnableLambda(execute_query) | RunnableBranch(
            (lambda x: branch_condition(x) == "error", RunnableLambda(handle_error)),
            (lambda x: branch_condition(x) == "explain", RunnableLambda(generate_explanation)),
            RunnablePassthrough()
        )
        
        return full_chain
    
    def process_question(self, question):
        """Process a natural language question through the full chain"""
        try:
            chain = self.create_runnable_chain()
            
            # Run the chain
            result = chain.invoke({"question": question})
            
            return {
                "question": question,
                "sql_query": result.get("query", ""),
                "dataframe": result.get("df"),
                "explanation": result.get("explanation", "No explanation generated"),
                "raw_results": result.get("raw_results")
            }
        except Exception as e:
            # Print detailed error for debugging
            print(f"Error in process_question: {e}")
            traceback.print_exc()
            return {
                "question": question,
                "sql_query": "",
                "dataframe": None,
                "explanation": f"Error processing your question: {str(e)}",
                "raw_results": None
            }
    
    def close(self):
        """Close method for compatibility - connections are now managed per thread"""
        pass

# The following functions are for Streamlit app compatibility
def get_sql_template():
    """Return the SQL template"""
    return sql_template

def get_explanation_template():
    """Return the explanation template"""
    return explanation_template

def get_sql_assistant(db_path="company.db"):
    """Create and return a SQLAssistant instance"""
    return SQLAssistant(
        system_message="",
        sql_template=sql_template,
        explanation_template=explanation_template,
        db_path=db_path
    )

# Test function
def test_assistant():
    """Test the assistant with sample questions"""
    assistant = SQLAssistant(
        system_message="",
        sql_template=sql_template,
        explanation_template=explanation_template,
        db_path="company.db"
    )
    
    test_questions = [
        "Show me all active employees",
        "What is the total sales amount?",
        "How many users made purchases?",
        "How many employees have salary of 100000?"
    ]
    
    for question in test_questions:
        print(f"\n{'='*50}")
        print(f"Question: {question}")
        result = assistant.process_question(question)
        print(f"SQL Query:\n{result['sql_query']}")
        print(f"\nExplanation:\n{result['explanation']}")
        if result['dataframe'] is not None and not result['dataframe'].empty:
            print(f"\nData:\n{result['dataframe']}")

if __name__ == "__main__":
    # Test the assistant
    test_assistant()