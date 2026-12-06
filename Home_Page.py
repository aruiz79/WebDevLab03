import streamlit as st

st.title("🌎International Business Country Guide🌎")

st.header("CS 1301")
st.subheader("Team 28, Web Development Lab 03/04")
st.subheader("Brandon Gonzalez Angel, Alejandro Ruiz")

st.write(
    "Country Explorer is designed for people interested in international business. "
    "It helps users compare countries' populations, land areas, capitals, regions, "
    "languages, currencies, and listed UTC offsets.")
st.subheader("Pages")
st.write("""
- **Country Explorer (Data Page):** Choose two countries to compare their key facts, flags,
  population, and land area using real information from the countries.dev API.
- **International Business Chatbot:** Get general tips for preparing for an international
  business conversation. This chatbot remembers your conversation, but it does not look up
  live country data.
- **Country AI Agent:** Ask questions in plain English and the agent chooses the right tool
  to answer using live country data. It can compare two countries, show a country's
  approximate map location, calculate population density, and find the time difference
  between two countries. An expandable "What the agent did" section shows which tools it
  called and what they returned.
""")
