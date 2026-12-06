import os
from urllib.parse import quote

import pandas as pd
import requests
import streamlit as st
from pydantic_ai import Agent

st.set_page_config(page_title="Country AI Agent", page_icon="🌎")
st.title("Country AI Agent 🌎")
st.write("Ask me to compare countries or show a country's approximate map location.")

try:
    os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]
except Exception:
    st.error("Add GOOGLE_API_KEY to your Streamlit app secrets to use the agent.")
    st.stop()

# TODO: Write your two API data-processing functions here by hand.
# Give each function type hints and a docstring, then add both to the tools list below.


# AI helped write this helper for the comparison and map tools.
def find_country(country_name):
    """Find one country record from countries.dev using its name."""
    url = f"https://countries.dev/name/{quote(country_name)}"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    matches = response.json()

    exact_matches = [
        country
        for country in matches
        if country["name"].casefold() == country_name.casefold()
    ]
    if exact_matches:
        return exact_matches[0]
    if len(matches) == 1:
        return matches[0]
    raise ValueError("Please enter a more specific country name.")


# AI helped write this tool for side-by-side country comparison.
def compare_countries(country_one,country_two):
    """Compare basic country facts for two country names."""
    first = find_country(country_one)
    second = find_country(country_two)

    rows = []
    for country in [first, second]:
        rows.append(
            {
                "Country": country["name"],
                "Region": country.get("region", "N/A"),
                "Languages": ", ".join(
                    language["name"] for language in country.get("languages", [])
                )
                or "N/A",
                "Currencies": ", ".join(
                    currency["name"] for currency in country.get("currencies", [])
                )
                or "N/A",
                "UTC Offsets": ", ".join(country.get("timezones", [])) or "N/A",
                "Population": country.get("population"),
                "Land Area (km²)": country.get("area"),
            }
        )

    return {"countries": rows}


# AI helped write this tool for the plan's approximate country map feature.
def get_country_map_location(country_name):
    """Return a country's approximate latitude and longitude for a map."""
    country = find_country(country_name)
    coordinates = country.get("latlng")
    if not coordinates or len(coordinates) != 2:
        raise ValueError("Map coordinates are not available for that country.")

    return {
        "country": country["name"],
        "latitude": coordinates[0],
        "longitude": coordinates[1],
    }


# AI helped write the agent setup, chat history, and tool display below.
agent = Agent(
    "google:gemini-3.8-flash",
    instructions=(
        "You are a friendly assistant for people preparing for international business. "
        "Keep answers short, respectful, and practical. Use the tools for country comparisons "
        "and map locations. Do not guess country facts. Explain that the map location is approximate."
    ),
    tools=[
        compare_countries,
        get_country_map_location,
        # TODO: Add the two API functions
    ],
)

if "agent_chat_messages" not in st.session_state:
    st.session_state.agent_chat_messages = [
        {
            "role": "assistant",
            "content": "Hi! Ask me to compare countries or show a country's approximate map location.",
        }
    ]

if "agent_message_history" not in st.session_state:
    st.session_state.agent_message_history = []

for message in st.session_state.agent_chat_messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

prompt = st.chat_input("Ask about one or two countries")

if prompt:
    st.session_state.agent_chat_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    try:
        with st.spinner("Checking country information..."):
            result = agent.run_sync(
                prompt,
                message_history=st.session_state.agent_message_history,
            )
        answer = result.output
        st.session_state.agent_message_history = result.all_messages()

        st.session_state.agent_chat_messages.append(
            {"role": "assistant", "content": answer}
        )
        with st.chat_message("assistant"):
            st.write(answer)
            with st.expander("What the agent did"):
                used_tool = False
                for message in result.new_messages():
                    for part in message.parts:
                        if part.part_kind == "tool-call":
                            used_tool = True
                            st.write(
                                "Called",
                                part.tool_name,
                                "with",
                                part.args_as_dict(),
                            )
                        elif part.part_kind == "tool-return":
                            st.write(part.tool_name, "returned", part.content)
                            if (
                                part.tool_name == "compare_countries"
                                and isinstance(part.content, dict)
                            ):
                                rows = part.content.get("countries", [])
                                if rows:
                                    st.dataframe(rows, use_container_width=True)
                            elif (
                                part.tool_name == "get_country_map_location"
                                and isinstance(part.content, dict)
                            ):
                                location = part.content
                                st.map(
                                    pd.DataFrame(
                                        [
                                            {
                                                "lat": location["latitude"],
                                                "lon": location["longitude"],
                                            }
                                        ]
                                    )
                                )
                if not used_tool:
                    st.write("No tools were called for this reply.")
    except Exception:
        answer = "Sorry, something went wrong. Please try again."
        st.session_state.agent_chat_messages.append(
            {"role": "assistant", "content": answer}
        )
        with st.chat_message("assistant"):
            st.write(answer)
