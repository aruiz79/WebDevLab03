import streamlit as st

st.title("🌎International Business Country Guide🌎")

st.header("CS 1301")
st.subheader("Team 28, Web Development Lab 03")
st.subheader("Brandon Gonzalez Angel, Alejandro Ruiz")

st.write(
    "Country Explorer is designed for people interested in international business. "
    "It helps users compare countries' populations, land areas, capitals, regions, "
    "languages, currencies, and listed UTC offsets.")
st.subheader("Pages")
st.write("""
    Country Explorer (Data Page): Choose two countries to compare their key facts, flags, population,
    and land area using real information from the countries.dev API.
    
    Chatbot: Chat about countries, geography, and international business. This chatbot remembers
    conversations, but does not look up live country API data.
    
    Agent: In the works (Lab 4)
    """)

