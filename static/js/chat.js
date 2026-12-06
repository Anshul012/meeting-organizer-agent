

const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const chatMessages = document.getElementById("chatMessages");
const sendBtn = document.getElementById("sendBtn");


// Maintain conversation history
let conversationHistory = [];


// Display a message in the chat window

function addMessage(message, sender) {

    const welcomeMessage = document.querySelector(".welcome-message");

    if (welcomeMessage) {
        welcomeMessage.remove();
    }

    const messageContainer = document.createElement("div");
    messageContainer.classList.add("message");

    messageContainer.classList.add(
        sender === "user" ? "user-message" : "ai-message"
    );

    const messageBubble = document.createElement("div");
    messageBubble.classList.add("message-bubble");

    if (sender === "ai" && window.marked && window.DOMPurify) {

        const formattedHTML = marked.parse(message);

        messageBubble.innerHTML = DOMPurify.sanitize(formattedHTML);

    } else {

        messageBubble.textContent = message;

    }

    messageContainer.appendChild(messageBubble);
    chatMessages.appendChild(messageContainer);

    chatMessages.scrollTop = chatMessages.scrollHeight;

    return messageContainer;
}


// Submit message to AI Agent API
chatForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    const message = messageInput.value.trim();

    if (!message || sendBtn.disabled) {
        return;
    }

    // Display user message
    addMessage(message, "user");

    // Add user message to conversation history
    conversationHistory.push({
        role: "user",
        content: message
    });

    // Clear input
    messageInput.value = "";
    messageInput.style.height = "auto";

    sendBtn.disabled = true;

    // Show loading message
    const loadingMessage = addMessage("Thinking...", "ai");

    try {

        const response = await fetch("/agent/chat", {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                prompt: message,
                conversation_history: conversationHistory
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Unable to process your request"
            );
        }

        if (!data.success) {
            throw new Error("The AI Agent could not process your request");
        }

        const agentResponse = data.agent_response;

        // Update loading message with actual response
        const responseBubble = loadingMessage.querySelector(".message-bubble");

        responseBubble.innerHTML = DOMPurify.sanitize(
            marked.parse(agentResponse)
        );

        // Add assistant response to conversation history
        conversationHistory.push({
            role: "assistant",
            content: agentResponse
        });

    } catch (error) {

        loadingMessage.querySelector(".message-bubble").textContent =
            "Error: " + error.message;

        // Remove the failed user message from history
        conversationHistory.pop();

        console.error("Chat API Error:", error);

    } finally {

        sendBtn.disabled = false;
        messageInput.focus();

    }

});


// Enter to send, Shift + Enter for new line
messageInput.addEventListener("keydown", function (event) {

    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        chatForm.requestSubmit();
    }

});


// Automatically resize textarea
messageInput.addEventListener("input", function () {

    this.style.height = "auto";
    this.style.height = Math.min(this.scrollHeight, 130) + "px";

});


const logoutBtn = document.getElementById("logoutBtn");

if (logoutBtn) {
    logoutBtn.addEventListener("click", async function () {

        try {
            const response = await fetch("/auth/logout", {
                method: "POST",
                credentials: "same-origin"
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(data.detail || "Logout failed");
            }

            // Clear frontend conversation history
            conversationHistory = [];

            // Redirect to login page
            window.location.assign("/login");

        } catch (error) {
            console.error("Logout Error:", error);
            alert("Unable to logout. Please try again.");
        }

    });
}