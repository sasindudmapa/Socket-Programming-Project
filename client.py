import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, filedialog, messagebox
import os

FORMAT = "utf-8"
DISCONNECT_MESSAGE = "!DISCONNECT"
SERVER = "104.214.184.167"  
PORT = 5000
ADDR = (SERVER, PORT)
HEADER = 4096


class ChatClientGUI:
    def __init__(self):
        self.client = None
        self.username = None

        # Create downloads folder
        if not os.path.exists("downloads"):
            os.makedirs("downloads")

        self.window = tk.Tk()
        self.window.title("Chat Client with File Transfer")
        self.window.geometry("500x600")
        self.window.resizable(False, False)

        # Login Frame
        self.login_frame = tk.Frame(self.window)
        self.login_frame.pack(pady=25)

        tk.Label(self.login_frame, text="Enter Username:", font=("Arial", 12)).pack()
        self.username_entry = tk.Entry(self.login_frame, font=("Arial", 12), width=25)
        self.username_entry.pack(pady=5)

        tk.Button(self.login_frame, text="Connect",
                  command=self.connect_to_server, font=("Arial", 12)).pack(pady=10)

        # Chat Frame
        self.chat_frame = tk.Frame(self.window)

        self.chat_box = scrolledtext.ScrolledText(
            self.chat_frame, width=55, height=20, state="disabled", font=("Arial", 11)
        )
        self.chat_box.pack(pady=10)

        self.msg_entry = tk.Entry(self.chat_frame, width=35, font=("Arial", 12))
        self.msg_entry.pack(side=tk.LEFT, padx=5)

        tk.Button(self.chat_frame, text="Send", command=self.send_message).pack(side=tk.LEFT)
        tk.Button(self.chat_frame, text="Send File", command=self.send_file).pack(side=tk.LEFT)

        self.window.bind("<Return>", lambda event: self.send_message())

    #Connect to server 
    def connect_to_server(self):
        username = self.username_entry.get().strip()
        if username == "":
            messagebox.showwarning("Warning", "Username cannot be empty.")
            return

        self.username = username
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        try:
            self.client.connect(ADDR)
        except:
            messagebox.showerror("Error", f"Cannot connect to {SERVER}:{PORT}")
            return

        # Send username
        self.client.send(username.encode(FORMAT))

        # Switch UI
        self.login_frame.pack_forget()
        self.chat_frame.pack()

        threading.Thread(target=self.receive_messages, daemon=True).start()

    # Receive messages 
    def receive_messages(self):
        while True:
            try:
                header = self.client.recv(HEADER)
                if not header:
                    self.add_message("Server disconnected.")
                    break

                # File transfer
                if header.startswith(b"FILE:"):
                    parts = header.decode(FORMAT).split(":")
                    filename = parts[1]
                    filesize = int(parts[2])

                    # Ignore own files
                    if filename.startswith(f"{self.username}_"):
                        remaining = filesize
                        while remaining > 0:
                            chunk = self.client.recv(min(HEADER, remaining))
                            remaining -= len(chunk)
                        continue

                    self.add_message(f"[SERVER] Receiving file: {filename}")
                    filepath = os.path.join("downloads", filename)
                    remaining = filesize
                    with open(filepath, "wb") as f:
                        while remaining > 0:
                            chunk = self.client.recv(min(HEADER, remaining))
                            remaining -= len(chunk)
                            f.write(chunk)

                    self.add_message(f"[SERVER] File saved: downloads/{filename}")
                    continue

                # Normal message
                message = header.decode(FORMAT)

                # Skip own messages
                if message.startswith(f"{self.username} ~"):
                    continue

                self.add_message(message)

            except:
                self.add_message("Connection lost.")
                break

    #  Send text message 
    def send_message(self):
        msg = self.msg_entry.get().strip()
        if msg == "":
            return

        if msg == DISCONNECT_MESSAGE:
            self.client.send(msg.encode(FORMAT))
            self.window.destroy()
            return

        self.client.send(msg.encode(FORMAT))
        self.add_message(f"[Me] {msg}")
        self.msg_entry.delete(0, tk.END)

    # Send file 
    def send_file(self):
        file_path = filedialog.askopenfilename()
        if not file_path:
            return

        filename = os.path.basename(file_path)
        filesize = os.path.getsize(file_path)

        # Prepend username
        send_filename = f"{self.username}_{filename}"
        header = f"FILE:{send_filename}:{filesize}".encode(FORMAT)
        self.client.send(header)

        with open(file_path, "rb") as f:
            while chunk := f.read(HEADER):
                self.client.sendall(chunk)

        self.add_message(f"[Me] Sent file: {filename}")

    # Add message 
    def add_message(self, text):
        self.chat_box.config(state="normal")
        self.chat_box.insert(tk.END, text + "\n")
        self.chat_box.config(state="disabled")
        self.chat_box.yview(tk.END)

    # run GUI 
    def run(self):
        self.window.mainloop()


if __name__ == "__main__":
    ChatClientGUI().run()






