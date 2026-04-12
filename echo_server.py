import socket
from http import HTTPStatus
from urllib.parse import parse_qs, urlparse


HOST = "127.0.0.1"
PORT = 5000
BUFFER_SIZE = 1024
END_OF_STREAM = "\r\n\r\n"


def get_status_line(path: str) -> str:
    parsed_url = urlparse(path)
    query_params = parse_qs(parsed_url.query)
    raw_status = query_params.get("status", [None])[0]

    if not raw_status:
        return "200 OK"

    try:
        status_code = int(raw_status)
        reason = HTTPStatus(status_code).phrase
        return f"{status_code} {reason}"
    except (ValueError, TypeError):
        return "200 OK"


def parse_request(request_data: str) -> tuple[str, str, list[str]]:
    lines = request_data.split("\r\n")
    request_line = lines[0]

    method, path, _ = request_line.split(" ", maxsplit=2)

    headers = []
    for line in lines[1:]:
        if line == "":
            break
        headers.append(line)

    return method, path, headers


def build_response_body(method: str, client_address: tuple[str, int], status_line: str, headers: list[str]) -> str:
    body_lines = [
        f"Request Method: {method}",
        f"Request Source: {client_address}",
        f"Response Status: {status_line}",
    ]
    body_lines.extend(headers)
    return "\r\n".join(body_lines)


def build_http_response(status_line: str, body: str) -> bytes:
    body_bytes = body.encode("utf-8")
    response = (
        f"HTTP/1.1 {status_line}\r\n"
        f"Content-Type: text/plain; charset=UTF-8\r\n"
        f"Content-Length: {len(body_bytes)}\r\n"
        f"Connection: close\r\n"
        f"\r\n"
    )
    return response.encode("utf-8") + body_bytes


def handle_client(connection: socket.socket, client_address: tuple[str, int]) -> None:
    client_data = ""

    with connection:
        while True:
            data = connection.recv(BUFFER_SIZE)
            if not data:
                break

            client_data += data.decode("utf-8", errors="replace")

            if END_OF_STREAM in client_data:
                break

        if not client_data:
            return

        method, path, headers = parse_request(client_data)
        status_line = get_status_line(path)
        response_body = build_response_body(method, client_address, status_line, headers)
        http_response = build_http_response(status_line, response_body)

        connection.sendall(http_response)


def run_server() -> None:
    with socket.socket() as server_socket:
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((HOST, PORT))
        server_socket.listen()

        try:
            while True:
                client_connection, client_address = server_socket.accept()
                handle_client(client_connection, client_address)
        except KeyboardInterrupt:
            print("\nСервер остановлен")


if __name__ == "__main__":
    run_server()
