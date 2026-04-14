"""
Model Selection UI Component — Gemini + Groq
Renders provider-aware model selection interface.
"""

import streamlit as st
import time
from typing import Dict, Any, Optional, Callable


PROVIDER_DISPLAY = {
    "gemini": {
        "label": "Google Gemini",
        "icon": "🔵",
        "color": "#4a9eff",
    },
    "groq": {
        "label": "Groq (Llama)",
        "icon": "🟠",
        "color": "#ff6b2b",
    },
}


class ModelSelectionComponent:
    """Model Selection UI Component — supports Gemini and Groq."""

    def __init__(self):
        pass

    def get_provider_info(self, provider: str) -> Dict[str, str]:
        return PROVIDER_DISPLAY.get(provider, {"label": provider.title(), "icon": "🤖", "color": "#888"})

    def display_loading_state(self, message: str = "Loading models..."):
        with st.spinner(message):
            time.sleep(0.1)

    def display_error_state(self, error_msg: str, info_msg: str = None):
        st.error(error_msg)
        if info_msg:
            st.info(info_msg)

    def display_success_message(self, message: str):
        st.success(message)

    def render_page_header(self):
        st.markdown("### 🤖 Select AI Model")
        st.markdown("Choose the AI engine that powers your Decepticon agent swarm.")

    def render_current_model_info(
        self, current_model: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Show current model info. Returns True if user clicks Change Model."""
        if not current_model:
            return False

        provider = current_model.get("provider", "gemini")
        pinfo = self.get_provider_info(provider)
        model_name = current_model.get("display_name", current_model.get("model_name", ""))

        st.success(f"✅ Current Model: {pinfo['icon']} {model_name}")
        st.info(f"🤖 Provider: {pinfo['label']}  |  📦 Model ID: `{current_model.get('model_name', '')}`")
        st.markdown("---")

        if st.button("🔄 Change Model", use_container_width=True):
            return True

        return False

    def render_initialize_button(self, label: str = "Initialize AI Agents") -> bool:
        return st.button(label, type="primary", use_container_width=True)

    def render_complete_selection_ui(
        self,
        current_model: Optional[Dict[str, Any]] = None,
        callbacks: Optional[Dict[str, Callable]] = None,
        available_models: Optional[list] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Render full model selection UI.

        Args:
            current_model: Already-selected model (if any)
            callbacks: {"on_model_change": fn}
            available_models: List of model dicts to display

        Returns:
            Selected model dict, or None if nothing selected yet.
        """
        if callbacks is None:
            callbacks = {}

        self.render_page_header()

        # If model already selected, show info + change button
        if current_model:
            if self.render_current_model_info(current_model):
                if "on_model_change" in callbacks:
                    callbacks["on_model_change"]()
            return None

        # No models provided — show fallback
        if not available_models:
            st.warning("No models available. Check your API keys in .env")
            return None

        # Group models by provider
        by_provider: Dict[str, list] = {}
        for m in available_models:
            p = m.get("provider", "gemini")
            by_provider.setdefault(p, []).append(m)

        selected_model = None

        for provider, models in by_provider.items():
            pinfo = self.get_provider_info(provider)
            st.markdown(f"#### {pinfo['icon']} {pinfo['label']}")

            for model in models:
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**{model.get('display_name', model['model_name'])}**")
                    if model.get("description"):
                        st.caption(model["description"])
                with col2:
                    if st.button(
                        "Select",
                        key=f"select_{model['model_name']}",
                        type="primary",
                        use_container_width=True,
                    ):
                        selected_model = model

            st.markdown("")

        return selected_model

    def show_loading_screen(self, model_info: Dict[str, Any]):
        provider = model_info.get("provider", "gemini")
        pinfo = self.get_provider_info(provider)
        model_name = model_info.get("display_name", model_info.get("model_name", ""))

        _, col, _ = st.columns([1, 2, 1])
        with col:
            st.markdown(f"""
            <div style="text-align: center; padding: 60px 0;">
                <h2>{pinfo['icon']} Setting up {model_name}</h2>
                <p style="opacity: 0.7;">Initializing {pinfo['label']} agents for red team operations...</p>
                <p style="opacity: 0.5; font-size: 0.8em;">Model: {model_info.get('model_name', '')}</p>
            </div>
            """, unsafe_allow_html=True)

            progress_bar = st.progress(0)
            for i in range(100):
                time.sleep(0.01)
                progress_bar.progress(i + 1)

        return st.empty()

    def render_initialization_ui(
        self,
        model_info: Dict[str, Any],
        status: str = "initializing",
        error_message: str = None,
    ) -> Optional[str]:
        provider = model_info.get("provider", "gemini")
        pinfo = self.get_provider_info(provider)
        model_name = model_info.get("display_name", model_info.get("model_name", ""))

        if status == "initializing":
            with st.spinner(f"Initializing {pinfo['icon']} {model_name}..."):
                time.sleep(0.1)

        elif status == "success":
            st.success(f"✅ {model_name} initialized successfully!")
            st.info(f"🤖 Using {pinfo['label']} — {model_name}")
            time.sleep(1.0)
            return "success"

        elif status == "error":
            st.error(f"❌ Initialization failed: {error_message or 'Unknown error'}")

            if provider == "gemini":
                st.info(
                    "Troubleshooting:\n"
                    "- Check GOOGLE_API_KEY in your .env file\n"
                    "- Key must start with AIza\n"
                    "- Visit makersuite.google.com/app/apikey"
                )
            elif provider == "groq":
                st.info(
                    "Troubleshooting:\n"
                    "- Check GROQ_API_KEY in your .env file\n"
                    "- Key must start with gsk_\n"
                    "- Visit console.groq.com"
                )

            col1, col2 = st.columns(2)
            with col1:
                if st.button("🔄 Retry", use_container_width=True):
                    return "retry"
            with col2:
                if st.button("⬅️ Back", use_container_width=True):
                    return "back"

        return None

    def display_provider_status(self, status_info: Dict[str, Any]):
        provider = status_info.get("provider", "gemini")
        pinfo = self.get_provider_info(provider)

        if status_info.get("type") == "success":
            if status_info.get("api_key_valid"):
                st.success(f"✅ {pinfo['label']} API key validated successfully")
            else:
                st.error(f"❌ {pinfo['label']} API key is invalid or missing")