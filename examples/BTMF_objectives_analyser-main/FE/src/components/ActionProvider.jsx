import axiosInstance from "../../api/axios";

class ActionProvider {
  constructor(createChatBotMessage, setStateFunc) {
    this.createChatBotMessage = createChatBotMessage;
    this.setState = setStateFunc;
  }

  async handleMessage(message) {
    // Create a unique ID for this message exchange
    const messageId = Date.now();
    
    // Add loading message with the ID
    const loadingMessage = {
      loading: true,
      type: 'bot',
      id: messageId,
      message: '...'
    };

    // Add the loading message to state
    this.setState(prevState => ({
      ...prevState,
      messages: [...prevState.messages, loadingMessage]
    }));

    try {
      const response = await axiosInstance.post('/chat', {
        message: message
      });

      // Update the message by finding it by ID
      this.setState(prevState => ({
        ...prevState,
        messages: prevState.messages.map(msg => 
          msg.id === messageId
            ? this.createChatBotMessage(response.data.response)
            : msg
        )
      }));

    } catch (error) {
      console.error('Error:', error);
      
      // Update the message by finding it by ID
      this.setState(prevState => ({
        ...prevState,
        messages: prevState.messages.map(msg => 
          msg.id === messageId
            ? this.createChatBotMessage('Sorry, I encountered an error.')
            : msg
        )
      }));
    }
  }

  updateChatbotState(message) {
    this.setState(prevState => ({
      ...prevState,
      messages: [...prevState.messages, message]
    }));
  }
}

export default ActionProvider;