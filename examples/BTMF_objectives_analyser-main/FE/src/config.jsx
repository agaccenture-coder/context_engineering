import { createChatBotMessage } from 'react-chatbot-kit';

const BotAvatar = () => {
  return (
    <div className="react-chatbot-kit-chat-bot-avatar-container">
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="1.5">
        {/* Head */}
        <rect x="6" y="4" width="12" height="12" rx="2" />
        {/* Eyes */}
        <circle cx="9" cy="9" r="1.5" />
        <circle cx="15" cy="9" r="1.5" />
        {/* Antenna */}
        <line x1="12" y1="2" x2="12" y2="4" />
        <circle cx="12" cy="2" r="0.5" />
        {/* Mouth */}
        <path d="M9 12.5h6" strokeLinecap="round" />
        {/* Neck */}
        <path d="M12 16v2" />
        {/* Body */}
        <rect x="8" y="18" width="8" height="4" rx="1" />
        {/* Left Arm */}
        <path d="M8 19H5c-0.5 0-1-0.5-1-1v-4c0-0.5 0.5-1 1-1h2" />
        {/* Right Arm */}
        <path d="M16 19h3c0.5 0 1-0.5 1-1v-4c0-0.5-0.5-1-1-1h-2" />
      </svg>
    </div>
  );
};

const UserAvatar = () => {
  return (
    <div className="react-chatbot-kit-user-avatar-container">
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2">
        <circle cx="12" cy="8" r="4"/>
        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
      </svg>
    </div>
  );
};

const config = {
  initialMessages: [
    createChatBotMessage('Hello! How can I help you today?'),
  ],
  botName: 'BTMF Chatbot',
  customComponents: {
    botAvatar: (props) => <BotAvatar {...props} />,
    userAvatar: (props) => <UserAvatar {...props} />
  },
  customStyles: {
    botMessageBox: {
      backgroundColor: '#999999',
    },
    chatButton: {
      backgroundColor: '#9747FF',
    },
  },
  withLoadingIndicator: false,
};

export default config;