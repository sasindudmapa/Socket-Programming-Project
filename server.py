import socket
import threading
import os




# ----------------------------SERVER CONFIGURATION----------------------------

FORMAT = 'utf-8'          # Encoding format
PORT = 5000               # Server port
SERVER = "0.0.0.0"        # Listen on all network interfaces
ADDR = (SERVER, PORT)     # Server address
DISCONNECT_MESSAGE = "!DISCONNECT"   # Disconnect command  
LISTENER_LIMIT = 10       # Max waiting connections
HEADER = 4096             # Max data size per receive (4 KB)

active_clients = []       # List of connected clients (username, socket)





# ----------------------------BROADCAST FUNCTION----------------------------

def broadcast(raw_bytes):
    # Send the same message or file data to ALL connected clients
    for username, client in active_clients:
        try:
            client.sendall(raw_bytes)
        except:
            pass





# ----------------------------LISTEN FOR MESSAGES FROM ONE CLIENT----------------------------

def listen_for_messages(client, username):
    # Keep listening to messages from this one client
    while True:
        try:
            header = client.recv(HEADER)  # Receive message or file header

            if not header:                # If nothing received → disconnected
                remove_client(client, username)
                break




            # -------------------FILE TRANSFER HANDLING-------------------

            if header.startswith(b"FILE:"):
                parts = header.decode(FORMAT).split(":")
                filename = parts[1]
                filesize = int(parts[2])

                new_filename = f"{username}_{filename}"  # Add sender name
                file_header = f"FILE:{new_filename}:{filesize}".encode(FORMAT)
                broadcast(file_header)                    # Send file header





                # Send file chunks to all clients
                remaining = filesize
                while remaining > 0:
                    chunk = client.recv(min(HEADER, remaining))
                    if not chunk:
                        break
                    remaining -= len(chunk)
                    broadcast(chunk)

                print(f"File {filename} sent by {username}.")
                continue




            # -------------------NORMAL TEXT MESSAGE-------------------
            message = header.decode(FORMAT)

            if message == DISCONNECT_MESSAGE:     # User wants to disconnect
                remove_client(client, username)
                break

            broadcast(f"{username} ~ {message}".encode(FORMAT))  # Send message

        except:
            remove_client(client, username)  # Error = disconnect
            break



# ----------------------------REMOVE CLIENT----------------------------

def remove_client(client, username):
    # Remove client from active client list
    for entry in active_clients:
        if entry[1] == client:
            active_clients.remove(entry)
            break

    try:
        client.close()     # Close the socket
    except:
        pass

    print(f"{username} disconnected.")
    broadcast(f"[SERVER] {username} left the chat.".encode(FORMAT))






# ----------------------------HANDLE NEW CLIENT----------------------------

def handle_client(client):


    # First message from client is the username
    try:
        username = client.recv(HEADER).decode(FORMAT)
    except:
        client.close()
        return

    active_clients.append((username, client))  # Add to list
    print(f"{username} joined the chat.")
    broadcast(f"[SERVER] {username} joined the chat.".encode(FORMAT))



    # Start listening to this client's messages
    threading.Thread(
        target=listen_for_messages,
        args=(client, username),
        daemon=True
    ).start()





# ----------------------------MAIN SERVER FUNCTION----------------------------

def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # Create socket

    try:
        server.bind(ADDR)   # Bind server to IP + port
        print(f"Server running on {SERVER}:{PORT}")
    except:
        print("Failed to bind server.")
        return

    server.listen(LISTENER_LIMIT)   # Start listening
    print("Server listening for connections...")



    # Accept new clients forever
    while True:
        client, address = server.accept()
        print(f"Client connected: {address[0]}:{address[1]}")

        # Create new thread for each client
        threading.Thread(
            target=handle_client,
            args=(client,),
            daemon=True
        ).start()




# --------------START SERVER--------------

if __name__ == "__main__":
    main()
