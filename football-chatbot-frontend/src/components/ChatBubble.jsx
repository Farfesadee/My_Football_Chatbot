export default function ChatBubble({ sender, text }) {
  const isUser = sender === "user";

  return (
    <div
      className={`flex items-start ${
        isUser ? "justify-end" : "justify-start"
      }`}
    >
      {/* Bot icon */}
      {!isUser && (
        <img
          src="https://cdn-icons-png.flaticon.com/512/2972/2972185.png"

          alt="coach icon"
          className="w-8 h-8 mr-2 mt-1"
        />
      )}

      <div
        className={`max-w-[75%] px-4 py-2 rounded-2xl shadow-md text-sm leading-relaxed ${
          isUser
            ? "bg-white text-black border border-gray-300"
            : "bg-green-600 text-white border border-green-800"
        }`}
      >
        {text}
      </div>
    </div>
  );
}
