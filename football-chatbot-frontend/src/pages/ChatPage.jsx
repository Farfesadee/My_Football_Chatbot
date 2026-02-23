import { useState, useRef, useEffect } from "react";
import ChatBubble from "../components/ChatBubble";
import MessageInput from "../components/MessageInput";
import ChatHeader from "../components/ChatHeader";

export default function ChatPage() {
  const [messages, setMessages] = useState([
    {
      sender: "bot",
      text: "Hey boss! Coach Europa reporting live — which club are we breaking down today?",
    },
  ]);

  const [isTyping, setIsTyping] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isTyping]);

  const sendMessage = async (text) => {
    if (!text.trim()) return;

    // Add user message
    setMessages((prev) => [...prev, { sender: "user", text }]);
    setIsTyping(true);

    try {
      const res = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: "frontend-user-1",
          message: text,
        }),
      });

      const data = await res.json();
      const botReply = data.reply || "Coach Europa is speechless 😅";

      // Add bot reply
      setMessages((prev) => [...prev, { sender: "bot", text: botReply }]);

    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          sender: "bot",
          text: "⚠️ Error connecting to Coach Europa. Is the backend running?",
        },
      ]);
    }

    setIsTyping(false);
  };

  return (
    <div className="h-full w-full flex items-center justify-center p-4">
      <div className="relative w-full max-w-2xl h-[80vh] bg-white/70 backdrop-blur-md rounded-2xl p-4 border border-white/40 shadow-xl flex flex-col">


        <ChatHeader />

        <div className="flex-1 overflow-y-auto pr-2 mt-3 space-y-3">
          {messages.map((msg, index) => (
            <ChatBubble key={index} sender={msg.sender} text={msg.text} />
          ))}

          {isTyping && (
            <div className="flex items-start">
              <img
                src="https://cdn-icons-png.flaticon.com/512/833/833314.png"
                alt="typing icon"
                className="w-8 h-8 mr-2 mt-1"
              />
              <div className="bg-green-600 text-white px-4 py-2 rounded-2xl border border-green-800 shadow-md">
                <span className="typing-dots">Coach Europa is typing</span>
              </div>
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        <MessageInput onSend={sendMessage} />
      </div>
    </div>
  );
}
