let socket = null;
let currentUserId = null;


const userIdInput = document.getElementById("user-id");
const connectionButton = document.getElementById("connect-button");
const connectionStatus = document.getElementById("connection-status");

const receiverIdInput = document.getElementById("receiver-id");
const loadChatButton = document.getElementById("load-chat-button");

const messagesContainer = document.getElementById("messages");

const messageInput = document.getElementById("message");
const sendButton = document.getElementById("send-button");

const digestContainer = document.getElementById("digest");


function clearMessages() {
    messagesContainer.innerHTML = "";
}


function scrollMessages() {
    messagesContainer.scrollTop =
        messagesContainer.scrollHeight;
}


function addMessage(
    content,
    senderId,
    type = "received"
) {
    const messageElement = document.createElement("div");

    messageElement.classList.add(
        "message",
        type
    );


    const label = document.createElement("span");

    label.classList.add("message-label");

    label.textContent =
        type === "sent"
            ? "You"
            : `User ${senderId}`;


    const text = document.createElement("span");

    text.textContent = content;


    messageElement.appendChild(label);
    messageElement.appendChild(text);

    messagesContainer.appendChild(messageElement);

    scrollMessages();
}


function addSystemMessage(message) {
    const element = document.createElement("p");

    element.classList.add("system-message");

    element.textContent = message;

    messagesContainer.appendChild(element);

    scrollMessages();
}


function addErrorMessage(message) {
    const element = document.createElement("p");

    element.classList.add("error-message");

    element.textContent = message;

    messagesContainer.appendChild(element);

    scrollMessages();
}


function showDigest(data) {
    digestContainer.classList.remove("hidden");


    let urgentPreview = "";

    if (
        data.urgent_messages &&
        data.urgent_messages.length > 0
    ) {
        urgentPreview = `
            <div class="digest-preview">

                <strong>Urgent message preview</strong>

                ${data.urgent_messages
                    .map(
                        message => `
                            <p>
                                ${message.username}:
                                ${message.content}
                            </p>
                        `
                    )
                    .join("")}

            </div>
        `;
    }


    let questionPreview = "";

    if (
        data.questions_waiting &&
        data.questions_waiting.length > 0
    ) {
        questionPreview = `
            <div class="digest-preview">

                <strong>Questions waiting</strong>

                ${data.questions_waiting
                    .map(
                        message => `
                            <p>
                                ${message.username}:
                                ${message.content}
                            </p>
                        `
                    )
                    .join("")}

            </div>
        `;
    }


    digestContainer.innerHTML = `
        <h3>Catch-Up Digest</h3>

        <div class="digest-stats">

            <div class="digest-item">
                ${data.missed_count} missed
            </div>

            <div class="digest-item">
                ${data.urgent_count} urgent
            </div>

            <div class="digest-item">
                ${data.question_count} questions
            </div>

        </div>

        ${urgentPreview}

        ${questionPreview}
    `;
}


connectionButton.addEventListener(
    "click",
    () => {

        const userId = userIdInput.value.trim();


        if (!userId) {
            alert("Enter your user ID");

            return;
        }


        if (socket) {
            socket.close();
        }


        currentUserId = Number(userId);


        const protocol =
            window.location.protocol === "https:"
                ? "wss"
                : "ws";


        socket = new WebSocket(
            `${protocol}://${window.location.host}/ws/${currentUserId}`
        );


        socket.onopen = () => {
            connectionStatus.textContent = "Online";

            connectionStatus.classList.remove(
                "offline"
            );

            connectionStatus.classList.add(
                "online"
            );

            connectionButton.textContent = "Reconnect";

            addSystemMessage(
                `Connected as user ${currentUserId}`
            );
        };


        socket.onmessage = event => {
            const data = JSON.parse(event.data);


            if (data.type === "catch_up_digest") {
                showDigest(data);

                return;
            }


            if (data.type === "live_message") {
                addMessage(
                    data.content,
                    data.sender_id,
                    "received"
                );

                return;
            }


            if (data.type === "offline_message") {
                addMessage(
                    data.content,
                    data.sender_id,
                    "received"
                );

                return;
            }


            if (data.type === "error") {
                addErrorMessage(data.message);
            }
        };


        socket.onclose = () => {
            connectionStatus.textContent = "Offline";

            connectionStatus.classList.remove(
                "online"
            );

            connectionStatus.classList.add(
                "offline"
            );
        };


        socket.onerror = error => {
            console.error(
                "WebSocket error:",
                error
            );
        };
    }
);


loadChatButton.addEventListener(
    "click",
    async () => {

        const receiverId =
            receiverIdInput.value.trim();


        if (!currentUserId) {
            alert("Connect first");

            return;
        }


        if (!receiverId) {
            alert("Enter receiver ID");

            return;
        }


        try {
            const response = await fetch(
                `/messages/${currentUserId}/${receiverId}`
            );


            if (!response.ok) {
                throw new Error(
                    "Unable to load chat"
                );
            }


            const data = await response.json();


            clearMessages();


            if (data.messages.length === 0) {
                addSystemMessage(
                    "No messages yet"
                );

                return;
            }


            data.messages.forEach(message => {

                const messageType =
                    message.sender_id === currentUserId
                        ? "sent"
                        : "received";


                addMessage(
                    message.content,
                    message.sender_id,
                    messageType
                );
            });

        } catch (error) {
            addErrorMessage(
                "Unable to load chat"
            );

            console.error(error);
        }
    }
);


sendButton.addEventListener(
    "click",
    sendMessage
);


messageInput.addEventListener(
    "keydown",
    event => {

        if (event.key === "Enter") {
            sendMessage();
        }
    }
);


function sendMessage() {
    const receiverId =
        receiverIdInput.value.trim();

    const content =
        messageInput.value.trim();


    if (
        !socket ||
        socket.readyState !== WebSocket.OPEN
    ) {
        alert("Connect to WebSocket first");

        return;
    }


    if (!receiverId) {
        alert("Enter receiver ID");

        return;
    }


    if (!content) {
        alert("Enter a message");

        return;
    }


    const message = {
        type: "send_message",
        receiver_id: Number(receiverId),
        content: content
    };


    socket.send(
        JSON.stringify(message)
    );


    addMessage(
        content,
        currentUserId,
        "sent"
    );


    messageInput.value = "";

    messageInput.focus();
}