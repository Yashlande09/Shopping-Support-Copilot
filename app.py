import os
import streamlit as st
from dotenv import load_dotenv
from google import genai
from pathlib import Path
from contextlib import nullcontext
from langfuse import get_client

from rag import create_vector_store, get_context

# Load environment variables from .env file
load_dotenv()

GEMINI_API = os.getenv("GEMINI_API")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

st.set_page_config(
    page_title="Support Copilot",
    page_icon=":robot_face:",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Shopping Support Copilot")
st.caption("This is AI-powered support copilot for shopping. It can help you with product recommendations, order tracking, and more.")

# Validate that the Gemini API key is set
client = None
if GEMINI_API:
    client = genai.Client(api_key=GEMINI_API)
else:
    st.error("GEMINI_API key is not set. Copy `.env.example` to `.env` and configure it.")

class NullObservation:
    def update(self, **kwargs):
        return None


langfuse = None
if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
    try:
        langfuse = get_client()
    except Exception as exc:
        st.warning(f"Langfuse tracing is unavailable: {exc}")


def observation(as_type, name, input=None, **kwargs):
    if langfuse is None:
        return nullcontext(NullObservation())

    try:
        return langfuse.start_as_current_observation(
            as_type=as_type,
            name=name,
            input=input,
            **kwargs
        )
    except Exception:
        return nullcontext(NullObservation())


@st.cache_resource
def load_support_prompt():
    prompt_path = Path("prompts/support_prompt_v1.txt")
    fallback_template = prompt_path.read_text(encoding="utf-8")

    if langfuse is None:
        return None, fallback_template

    try:
        remote_prompt = langfuse.get_prompt(
            "sqb-smart-shopping-assistant",
            label="production"
        )
        return remote_prompt, fallback_template
    except Exception as exc:
        st.warning(f"Could not load the Langfuse prompt; using the local prompt: {exc}")
        return None, fallback_template


support_prompt, fallback_prompt_template = load_support_prompt()

# Create vector store once per streamlit session
@st.cache_resource
def load_knowledge_base():
    return create_vector_store()

vector_store = load_knowledge_base()

# Create a text input for user queries
user_query = st.text_input(
    "Ask me anything about shopping support:", 
    placeholder="e.g., Can you recommend a good laptop for gaming?")

# Generate a response when the user submits a query
if st.button("Generate Answer"):
    if client is None:
        st.warning("Configure GEMINI_API before generating a response.")
        st.stop()

    if user_query:
        try:
            with observation(
                "span",
                "support_request",
                input={"question": user_query}
            ) as request_span:

                # 1. Retrieve relevant policy documents
                with observation(
                    "retriever",
                    "policy_retriever",
                    input={"question":user_query}
                ) as retrieval_span:
                    
                    with st.spinner("Searching knowledge base..."):
                        context, sources = get_context(vector_store, user_query)
                        retrieval_span.update(
                            output={
                                "sources": sources,
                                "context": context
                            }
                        )
                # print("Context:",context)
                # print("Sources:",sources)

                # 2. Build Prompt
                # prompt = prompt_template.format(
                #     context=context,
                #     question=user_query
                # )

                if support_prompt is not None:
                    prompt = support_prompt.compile(
                        context=context,
                        question=user_query
                    )
                else:
                    prompt = fallback_prompt_template.format(
                        context=context,
                        question=user_query
                    )

                # 3. Generate answer using Gemini
                with observation(
                    "generation",
                    "gemini-ans-generation",
                    model=GEMINI_MODEL,
                    input={"question":user_query}
                ) as generation:

                    with st.spinner("Generating response..."):
                        print("Prompt to Gemini:", prompt)
                        response = client.models.generate_content(
                            model=GEMINI_MODEL,
                            contents=prompt
                        )

                        answer = response.text or ""
                        # Capture token usage when returned by Gemini
                        usage_metadata = getattr(
                            response, "usage_metadata", None
                        )

                        

                            

                        generation.update(
                            output={
                                "answer": answer,
                                "retrieved_sources": sources
                            }
                        )

                st.subheader("Response:")
                st.write(response.text)
                st.subheader("Retrieved sources")
                for source in sources:
                    st.write(f"- {source}")

                

        except Exception as e:
            st.error(f"An error occurred while generating the response: {e}")
    else:
        st.warning("Please enter a query before generating an answer.")