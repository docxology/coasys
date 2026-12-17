# Coasys API documentation

Keep the [API surfaces index](README.md) and [fleet HTTP reference](../API.md)
aligned with the [FastAPI handlers](../../src/coasys_ops/api.py). Verify
status codes and body fields against the handlers and fixture tests. Keep
read-only queries, local configuration saves, and fleet actions distinct.
Use isolated fixture state when checking the API.
