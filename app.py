import streamlit as st
from main import SQLAssistant, sql_template, explanation_template  # Import the class and templates

def main():
    """
    Main function to run the Streamlit application.
    """
    st.title("Database Talker Chatbot")
    st.write("Ask questions in natural language about the company database and get answers.")

    # Initialize the SQL Assistant in session state if it doesn't exist
    if "assistant" not in st.session_state:
        st.session_state.assistant = SQLAssistant(
            system_message="",  # System message is not used in the chain
            sql_template=sql_template,
            explanation_template=explanation_template,
            db_path="company.db"
        )

    # Expander for showing the database schema
    with st.expander("Show Database Schema"):
        st.code(sql_template, language="sql")

    # Initialize session state for conversation history
    if "history" not in st.session_state:
        st.session_state.history = []

    # Get user question
    question = st.text_input("Ask your question:", key="question_input")

    # Submit button
    if st.button("Get Answer", key="get_answer_button"):
        if question:
            try:
                # Get the assistant from session state
                assistant = st.session_state.assistant

                # Process the question
                with st.spinner("Finding an answer..."):
                    result = assistant.process_question(question)

                # Store the interaction in history
                st.session_state.history.append({
                    "question": question,
                    "result": result
                })
                
            except Exception as e:
                st.error(f"An error occurred: {e}")
        else:
            st.warning("Please enter a question.")

    # Display conversation history
    if st.session_state.history:
        for i, interaction in enumerate(reversed(st.session_state.history)):
            st.markdown(f"**Question:** {interaction['question']}")
            
            result = interaction['result']
            
            st.markdown("**Output:**")
            st.markdown(result.get("explanation", "No explanation available."))

            with st.expander("Show Details"):
                st.markdown("**Generated SQL Query:**")
                st.code(result.get("sql_query", "No query generated."), language="sql")

                df = result.get("dataframe")
                if df is not None and not df.empty:
                    st.markdown("**Query Results:**")
                    st.dataframe(df)
                else:
                    st.markdown("No data returned from the query.")
            st.markdown("---")


if __name__ == "__main__":
    main()
