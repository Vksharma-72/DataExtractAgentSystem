from utils.langsmith_config import configure_langsmith, tracing_config

# Must run before any LangChain/LangGraph client is created.
configure_langsmith()

from agents.data_agent import data_agent
from langchain_core.messages import HumanMessage

if __name__ == "__main__":
    response = data_agent.invoke(
        {"messages":[HumanMessage(content="I want to extract the data from the API endpoint 'https://pokeapi.co/api/v2/pokemon' and save it to data/extract folder in the csv folder")],
         "route_response": ""},
        config=tracing_config("data-agent", entrypoint="main"),
    )

    print(response)