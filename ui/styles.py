"""Custom dark-charcoal, electric-violet, and subtle-blue SaaS styling for KNOX AI."""

import streamlit as st


def apply_custom_css() -> None:
    """Inject premium dark SaaS CSS into the Streamlit app."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

        :root {
            --bg-primary: #0b0d13;
            --bg-secondary: #131622;
            --bg-card: #181c2b;
            --border-subtle: rgba(139, 92, 246, 0.18);
            --accent-violet: #8b5cf6;
            --accent-blue: #3b82f6;
            --text-primary: #f8fafc;
            --text-muted: #94a3b8;
        }

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            color: var(--text-primary);
        }

        .stApp {
            background: radial-gradient(circle at top right, rgba(139, 92, 246, 0.08), transparent 40%),
                        radial-gradient(circle at bottom left, rgba(59, 130, 246, 0.06), transparent 40%),
                        var(--bg-primary);
        }

        section[data-testid="stSidebar"] {
            background-color: var(--bg-secondary);
            border-right: 1px solid var(--border-subtle);
        }

        .knox-card {
            background: linear-gradient(145deg, rgba(24, 28, 43, 0.95), rgba(19, 22, 34, 0.98));
            border: 1px solid var(--border-subtle);
            border-radius: 14px;
            padding: 1.25rem 1.4rem;
            margin-bottom: 1rem;
            transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
        }

        .knox-card:hover {
            transform: translateY(-2px);
            border-color: rgba(139, 92, 246, 0.45);
            box-shadow: 0 8px 24px rgba(139, 92, 246, 0.12);
        }

        .knox-metric-value {
            font-size: 2rem;
            font-weight: 700;
            background: linear-gradient(90deg, #f8fafc, #a78bfa);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0.2rem 0;
        }

        .knox-metric-label {
            font-size: 0.8rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--text-muted);
        }

        .knox-badge {
            display: inline-block;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            background: rgba(139, 92, 246, 0.16);
            color: #c4b5fd;
            border: 1px solid rgba(139, 92, 246, 0.35);
        }

        .knox-badge-blue {
            background: rgba(59, 130, 246, 0.16);
            color: #93c5fd;
            border: 1px solid rgba(59, 130, 246, 0.35);
        }

        .knox-header {
            font-size: 1.85rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            margin-bottom: 0.25rem;
        }

        .knox-subheader {
            color: var(--text-muted);
            font-size: 0.95rem;
            margin-bottom: 1.5rem;
        }

        .stButton > button {
            border-radius: 10px;
            border: 1px solid rgba(139, 92, 246, 0.4);
            background: linear-gradient(135deg, #7c3aed, #3b82f6);
            color: #ffffff;
            font-weight: 600;
            transition: all 0.2s ease;
        }

        .stButton > button:hover {
            filter: brightness(1.1);
            box-shadow: 0 4px 16px rgba(124, 58, 237, 0.35);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

