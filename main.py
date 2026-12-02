import os

from app import create_app

app = create_app()


if __name__ == "__main__":
    # Debug is OFF by default (the Werkzeug debugger can expose internals and
    # allow code execution). Enable locally only with FLASK_DEBUG=1 in .env.
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug, host="127.0.0.1", port=5001)
