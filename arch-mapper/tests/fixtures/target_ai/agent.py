"""Agent, memory, UI and tool invocation fixtures for the surface scanner."""

import gradio as gr
import streamlit as st
from langchain.agents import AgentExecutor, create_react_agent
from langchain.memory import ConversationBufferMemory
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_openai import ChatOpenAI

import tools


def build_agent():
    llm = ChatOpenAI(model="gpt-4o-mini")
    memory = ConversationBufferMemory()
    history = ChatMessageHistory()
    agent = create_react_agent(llm, [])
    executor = AgentExecutor(agent=agent, tools=[])
    return executor.run("hello"), memory, history


def invoke_tool():
    return tools.fetch_user_tool.run({"user_id": 1})


def collect_input():
    name = st.text_input("Name")
    prompt = st.chat_input("Ask")
    uploaded = st.file_uploader("Upload")
    return name, prompt, uploaded


def build_gradio():
    return gr.Interface(
        fn=lambda text: text,
        inputs=gr.Textbox(),
        outputs=gr.Textbox(),
    )
