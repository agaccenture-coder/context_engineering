// MessageParser.jsx
class MessageParser {
  constructor(actionProvider) {
    this.actionProvider = actionProvider;
  }

  parse(message) {
    // You can add message preprocessing here if needed
    const cleanMessage = message.trim();
    
    if (cleanMessage.length === 0) {
      return;
    }

    this.actionProvider.handleMessage(cleanMessage);
  }
}

export default MessageParser;