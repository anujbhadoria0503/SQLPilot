import streamlit as st
import requests
BACKEND_URL="http://127.0.0.1:8000"
st.set_page_config(page_title="SQLPilot",page_icon="🤖",layout="wide")
if "messages" not in st.session_state:
    st.session_state.messages=[]
def ask_master_agent(query:str):
    try:
        response=requests.post(f"{BACKEND_URL}/query",json={"query":query},timeout=120)
        if response.status_code==200:
            data=response.json()
            return {
                "answer":data.get("response","No response generated."),
                "sql_query":data.get("sql_query")
            }
        st.error(f"Backend error: {response.status_code}")
        st.code(response.text)
        return None
    except requests.exceptions.ConnectionError:
        st.error("Could not connect to Master Agent backend.")
        st.info("Make sure FastAPI is running on port 8000.")
        return None
    except requests.exceptions.Timeout:
        st.error("Request timed out.")
        return None
    except requests.exceptions.RequestException as e:
        st.error("Request failed.")
        st.code(str(e))
        return None
st.title("🤖 SQLPilot")
st.caption("Ask questions about your database or uploaded documents.")
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
query=st.chat_input("Ask anything...")
if query:
    st.session_state.messages.append({"role":"user","content":query})
    with st.chat_message("user"):
        st.markdown(query)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result=ask_master_agent(query)
        if result:
            answer=result["answer"]
            sql_query=result["sql_query"]
            st.markdown(answer)
            if sql_query:
                sql_text=f"**🔍 SQL Query**\n\n```sql\n{sql_query}\n```"
                st.markdown(sql_text)
                st.session_state.messages.append({
                    "role":"assistant",
                    "content":f"{answer}\n\n{sql_text}"
                })
            else:
                st.session_state.messages.append({
                    "role":"assistant",
                    "content":answer
                })
