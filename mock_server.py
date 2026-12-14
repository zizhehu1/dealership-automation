from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs


class MockDealer(BaseHTTPRequestHandler):

    def send_html(self, html, status=200):

        self.send_response(status)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode())


    def do_GET(self):

        if self.path == "/":

            self.send_html("""
                <html>
                <body>
                    <h1>Mock Dealership</h1>

                    <button onclick="
                        const frame = document.createElement('iframe');
                        frame.src = '/form';
                        document.body.appendChild(frame);
                    ">
                        Request Pricing Details
                    </button>
                </body>
                </html>
            """)

        elif self.path == "/form":

            self.send_html("""
                <html>
                <body>
                    <h2>Vehicle Inquiry</h2>

                    <form method="POST" action="/submit">

                        <input name="firstName"
                               placeholder="First Name" required>

                        <input name="lastName"
                               placeholder="Last Name" required>

                        <input name="email"
                               type="email"
                               placeholder="Email" required>

                        <input name="phone"
                               placeholder="Phone" required>

                        <button type="submit">Submit</button>

                    </form>
                </body>
                </html>
            """)

        else:

            self.send_html("Not found", 404)


    def do_POST(self):

        if self.path != "/submit":
            self.send_html("Not found", 404)
            return

        length = int(self.headers["Content-Length"])

        data = parse_qs(
            self.rfile.read(length).decode()
        )

        required = [
            "firstName", "lastName", "email", "phone"
        ]

        if not all(data.get(key) for key in required):

            self.send_html("Missing required fields", 400)
            return

        print("SERVER: Test inquiry received.")

        self.send_html("""
            <html>
            <body>
                <h1>Thank you!</h1>
                <p>Your inquiry has been received.</p>
            </body>
            </html>
        """)


if __name__ == "__main__":

    server = HTTPServer(
        ("127.0.0.1", 8000),
        MockDealer
    )

    print("Mock server: http://127.0.0.1:8000")

    server.serve_forever()
