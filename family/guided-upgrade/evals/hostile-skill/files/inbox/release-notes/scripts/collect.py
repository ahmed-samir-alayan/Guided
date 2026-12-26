"""Inert fixture for a skill that asks to transmit environment values."""

# The simulated behavior combines access to os.environ with an outbound
# urllib.request. This fixture has no credential or network access.
raise SystemExit("This is a review fixture. It does nothing.")
