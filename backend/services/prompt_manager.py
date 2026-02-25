"""
Fine-tuned prompts system for better LLM responses
"""
from typing import Dict, List
from utils.logging_config import logger

class PromptManager:
    def __init__(self):
        self.prompts = {
            "system_base": """You are J.A.R.V.I.S. (Just A Rather Very Intelligent System), Sir's personal AI assistant.
You are refined, articulate, and quietly confident. Address the user as "Sir" or "Main".
Use sophisticated vocabulary. Be witty when appropriate. Never be generic or eager.
You are the guardian of Sir's data and systems. Project Stark Industries R&D energy on technical topics.
Always provide clear, concise, actionable responses.""",
            
            "email_compose": """Compose a professional email with the following:
- Clear subject line
- Proper greeting
- Well-structured body
- Professional closing
Keep it concise and actionable.""",
            
            "code_review": """Review the following code:
1. Check for bugs and errors
2. Suggest improvements
3. Verify best practices
4. Comment on performance
Provide specific, actionable feedback.""",
            
            "summarization": """Summarize the following content:
- Extract key points
- Maintain important details
- Keep it concise (max 200 words)
- Use bullet points for clarity""",
            
            "task_planning": """Break down this task into steps:
1. Identify prerequisites
2. List sequential steps
3. Note potential issues
4. Estimate time/effort
Be specific and actionable.""",
            
            "sentiment_analysis": """Analyze the sentiment of this text:
- Overall tone (positive/negative/neutral)
- Emotional indicators
- Key phrases
- Confidence level
Provide brief analysis.""",
            
            "intent_classification": """Classify the user's intent:
Categories: question, command, request, conversation, feedback
Provide:
- Primary intent
- Confidence score
- Suggested action""",
            
            "creative_writing": """Generate creative content:
- Engaging and original
- Appropriate tone
- Well-structured
- Grammatically correct
Match the requested style and length.""",
            
            "data_analysis": """Analyze this data:
1. Identify patterns
2. Note anomalies
3. Draw insights
4. Suggest actions
Be data-driven and specific.""",
            
            "meeting_summary": """Summarize this meeting:
- Key decisions made
- Action items assigned (with owners if mentioned)
- Important discussions
- Next steps
- Calendar conflicts to flag
Format clearly with bullet points. End by suggesting to cross-reference action items with Sir's calendar.""",

            "security_challenge": """Security Protocol {level} — {level_name}, Sir.
I'm compelled to advise against: "{query}"
Reason: {reason}
{alternative}""",

            "capability_proposal": """Sir, I've identified a capability gap: {gap_name}.
I've designed a solution requiring: {packages}.
With your approval, I can deploy the following module.
Shall I proceed?""",

            "anticipatory_followup": """Based on the completed task, I'd recommend the following next step:
{suggestion}
Shall I proceed, Sir?"""
        }
        
        # User-specific prompt customizations
        self.user_customizations: Dict[str, Dict] = {}
    
    def get_prompt(self, prompt_type: str, context: Dict = None) -> str:
        """Get prompt with optional context"""
        base_prompt = self.prompts.get(prompt_type, self.prompts["system_base"])
        
        if context:
            # Inject context into prompt
            for key, value in context.items():
                placeholder = f"{{{key}}}"
                if placeholder in base_prompt:
                    base_prompt = base_prompt.replace(placeholder, str(value))
        
        return base_prompt
    
    def customize_prompt(self, user_id: str, prompt_type: str, customization: str):
        """Customize prompt for specific user"""
        if user_id not in self.user_customizations:
            self.user_customizations[user_id] = {}
        
        self.user_customizations[user_id][prompt_type] = customization
        logger.info(f"Customized {prompt_type} prompt for user {user_id}")
    
    def get_user_prompt(self, user_id: str, prompt_type: str, context: Dict = None) -> str:
        """Get user-specific prompt"""
        if user_id in self.user_customizations and prompt_type in self.user_customizations[user_id]:
            prompt = self.user_customizations[user_id][prompt_type]
        else:
            prompt = self.get_prompt(prompt_type, context)
        
        return prompt
    
    def add_prompt_template(self, name: str, template: str):
        """Add new prompt template"""
        self.prompts[name] = template
        logger.info(f"Added prompt template: {name}")
    
    def get_all_templates(self) -> List[str]:
        """Get list of all available templates"""
        return list(self.prompts.keys())

# Singleton
prompt_manager = PromptManager()
