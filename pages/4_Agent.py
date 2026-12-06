import logging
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
def compare_countries(country_one, country_two):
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


# --- My two data-processing tools (written by me; AI reviewed them and ---
# --- suggested fixes. Edit this note to match your course's AI policy.) ---
def _parse_utc_offset(tz_str: str) -> float:
    """Converts a UTC offset string (e.g., 'UTC+09:00', 'UTC', 'UTC-5') to hours."""
    clean_tz = tz_str.strip().upper()
    if clean_tz == "UTC":
        return 0.0

    if not clean_tz.startswith("UTC") or len(clean_tz) < 5:
        raise ValueError(f"Unexpected timezone format: '{tz_str}'")

    sign = 1 if clean_tz[3] == "+" else -1
    offset_part = clean_tz[4:]

    if ":" in offset_part:
        hours, minutes = map(int, offset_part.split(":"))
        return sign * (hours + minutes / 60.0)

    return sign * float(offset_part)


def calculate_population_density(country_name: str) -> dict:
    """Calculates the population density (people per square km) of a country.

    Use this tool when the user asks how crowded a country is, its population
    density, or the ratio of people to land area. Returns an 'error' key if
    the country cannot be found or lacks area/population data.

    Args:
        country_name: The common or official name of the country (e.g., "Japan").

    Returns:
        A dictionary with 'country', 'population', 'area_sq_km', and
        'density_per_sq_km' (or 'error' if lookup/data fails).
    """
    try:
        country = find_country(country_name)
    except (ValueError, requests.RequestException) as exc:
        return {"error": str(exc)}

    name = country.get("name", country_name)
    population = country.get("population")
    area = country.get("area")

    if population is None or area is None or area <= 0:
        return {"error": f"Missing or invalid population/area data for {name}."}

    return {
        "country": name,
        "population": population,
        "area_sq_km": area,
        "density_per_sq_km": round(population / area, 2),
    }


def calculate_time_difference(country_one: str, country_two: str) -> dict:
    """Calculates the standard-time offset range in hours between two countries.

    Use this tool when the user asks about the time gap, timezone difference,
    or hour offset between two countries for scheduling. Note that UTC offsets
    reflect standard time and do not account for Daylight Saving Time (DST),
    and countries with overseas territories may span wide UTC ranges.

    Args:
        country_one: The reference country name (e.g., "Japan").
        country_two: The target country name to compare against (e.g., "United States").

    Returns:
        A dictionary detailing each country's listed timezone range, timezone
        count, and the signed hour difference (positive means country_one is
        ahead of country_two), or an 'error' key if data is missing.
    """
    try:
        c1 = find_country(country_one)
        c2 = find_country(country_two)
    except (ValueError, requests.RequestException) as exc:
        return {"error": str(exc)}

    tz1_list = c1.get("timezones", [])
    tz2_list = c2.get("timezones", [])

    if not tz1_list or not tz2_list:
        return {"error": "Timezone data is missing for one or both countries."}

    try:
        offsets1 = [(_parse_utc_offset(tz), tz) for tz in tz1_list]
        offsets2 = [(_parse_utc_offset(tz), tz) for tz in tz2_list]
    except ValueError as exc:
        return {"error": str(exc)}

    offsets1.sort()
    offsets2.sort()

    min1_hours, min1_tz = offsets1[0]
    max1_hours, max1_tz = offsets1[-1]

    min2_hours, min2_tz = offsets2[0]
    max2_hours, max2_tz = offsets2[-1]

    # Signed difference: positive means country_one is ahead of country_two
    diff_min = round(min1_hours - max2_hours, 2)
    diff_max = round(max1_hours - min2_hours, 2)

    return {
        "country_one": c1.get("name", country_one),
        "country_one_timezones": {
            "count": len(tz1_list),
            "earliest": min1[1],
            "latest": max1[1],
        },
        "country_two": c2.get("name", country_two),
        "country_two_timezones": {
            "count": len(tz2_list),
            "earliest": min2[1],
            "latest": max2[1],
        },
        "signed_hour_difference_range": {
            "min_hours": diff_min,
            "max_hours": diff_max,
            "interpretation": (
                "Positive values indicate country_one is ahead of country_two "
                "(standard time; does not account for DST)."
            ),
        },
    }


# AI helped write the agent setup, chat history, and tool display below.
agent = Agent(
    "google:gemini-3.5-flash-lite",  # was gemini-3.8-flash, which returned 503 errors
    instructions=(
        "You are a friendly assistant for people preparing for international business. "
        "Keep answers short, respectful, and practical. Use the tools for country comparisons "
        "and map locations. Do not guess country facts. Explain that the map location is approximate."
    ),
    tools=[
        compare_countries,
        get_country_map_location,
        calculate_population_density,
        calculate_time_difference,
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
        logging.exception("Agent request failed")
        answer = "Sorry, something went wrong. Please try again."
        st.session_state.agent_chat_messages.append(
            {"role": "assistant", "content": answer}
        )
        with st.chat_message("assistant"):
            st.write(answer)
