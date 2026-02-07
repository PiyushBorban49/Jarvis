import langchain
from langgraph.graph import StateGraph,START,END
from langgraph.types import Command
from typing import Literal,Optional,TypedDict
from groq import Groq
import os
import requests
from dotenv import load_dotenv
load_dotenv()

GROQ_API_KEY=os.environ['GROQ_API_KEY']
ACCESS_TOKEN=os.environ['ACCESS_TOKEN']
API_URL=os.environ['API_URL']
POST_ENDPOINT=os.environ['POST_ENDPOINT']
USERINFO_ENDPOINT=os.environ['USERINFO_ENDPOINT']

client=Groq(api_key=GROQ_API_KEY)

class PostModuleState(TypedDict):
    USERQUERY:Optional[str]
    POST_MEDIA:Literal['Linkdin','Email','Calender']
    TYPE_OF_POST:Optional[Literal['video','audio']]
    POST_CONTENT:Optional[str]
    USER_GIVEN_CONTENT:Optional[bool]
    POST_IMAGE_URL:Optional[str]
    POST_VIDEO_URL:Optional[str]
    POST_AUDIO_URL:Optional[str]
    STATUS:Optional[Literal['success','failure']]   



#=============================Helper Functions=====================================
def get_user_urn():
    headers = {
        'Authorization': f'Bearer {ACCESS_TOKEN}',
        'Connection': 'Keep-Alive'
    }
    
    response = requests.get(API_URL + USERINFO_ENDPOINT, headers=headers)
    
    if response.status_code == 200:
        user_data = response.json()
        user_id = user_data.get('sub')
        
        if user_id and not user_id.startswith("urn:"):
            return f"urn:li:person:{user_id}"
        return user_id
        
    else:
        print(f"Error fetching user profile: {response.status_code}")
        print(response.text)
        return None
    

def post_to_linkedin(urn, message):
    headers = {
        'Authorization': f'Bearer {ACCESS_TOKEN}',
        'X-Restli-Protocol-Version': '2.0.0',
        'Content-Type': 'application/json'
    }
    
    post_data = {
        "author": urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {
                    "text": message
                },
                "shareMediaCategory": "NONE"
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        }
    }

    response = requests.post(API_URL + POST_ENDPOINT, headers=headers, json=post_data)

    if response.status_code == 201:
        print("Success! Post published.")
        print("Post ID:", response.json().get('id'))
    else:
        print(f"Failed to post. Status Code: {response.status_code}")
        print(response.text)


#=============================Decide Media=====================================
def decide_post_media(state: PostModuleState):
    query = state['USERQUERY']
    model = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role":"system",
                "content":
                        """
                            Decide which POST_MEDIA to take Email, Linkdin and Calender
                        """
            },
            {
                "role":"user",
                "content":
                        """
                            {query}
                        """
            }
        ]
    )
    return {'POST_MEDIA':model.choices[0].message.content}


#=============================Router=====================================
def router(state: PostModuleState) -> Command[Literal["email_router","linkdin_router","calender_router"]]:
    media = state['POST_MEDIA']
    if(media == "Email"):
        return Command(
            goto="email_router",
            update={}
        )
    elif(media == "Linkdin"):
        return Command(
            goto="linkdin_router",
            update={}
        )
    elif(media == "Calender"):
        return Command(
            goto="calender_router",
            update={}
        )
    return Command(goto=END)



#=============================Linkdin=====================================
def linkdin_router(state: PostModuleState)->Command[Literal['linkdin_user','linkdin_ai']]:
    if state['USER_GIVEN_CONTENT'] == True:
        return Command(
            goto="linkdin_user",
            update={}
        )
    else:
        return Command(
            goto="linkdin_ai",
            update={}
        )

def linkdin_user(state: PostModuleState):
    print("1. Authenticating...")
    user_urn = get_user_urn()
    text = input("ENTER YOUR LINKDIN CONTENT : ")
    if user_urn:
        print(f"Authenticated as: {user_urn}")
        print("2. Posting...")
        try:
            post_to_linkedin(user_urn, text)
        except Exception as e:
            print(f"Failed to post. Error: {e}")
            return {'STATUS':'failure'} 

    return {'STATUS':'success'}
        

def linkdin_ai(state: PostModuleState):
    print("1. Authenticating...")
    user_urn = get_user_urn()
    text = ""
    model = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role":"system",
                "content":
                        """
                            GENERATE A TEXT FOR LINKDIN POST ON SOMETHING RANDOM
                        """
            }
        ]
    )
    text = model.choices[0].message.content
    if user_urn:
        print(f"Authenticated as: {user_urn}")
        print("2. Posting...")
        try:
            post_to_linkedin(user_urn, text)
        except Exception as e:
            print(f"Failed to post. Error: {e}")
            return {'STATUS':'failure'} 

    return {'STATUS':'success'}



#=============================Email=====================================
def email_router(state : PostModuleState)->Command[Literal["email_user","email_ai"]]:
    if state.get('USER_GIVEN_CONTENT'):
        return Command(goto="email_user")
    else:
        return Command(goto="email_ai")

def email_user(state : PostModuleState):
    print("--- User Email Mode ---")
    # For now, we just simulate getting input and 'sending'
    # ideally we use an Email API like SendGrid or Gmail API
    content = state.get('POST_CONTENT') or input("Enter email content: ")
    print(f"Sending Email: {content}")
    # Simulating success
    return {'STATUS': 'success'}

def email_ai(state : PostModuleState):
    print("--- AI Email Mode ---")
    query = state.get('USERQUERY')
    model = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role":"system",
                "content": "Generate a professional email based on the user's request."
            },
            {
                "role":"user",
                "content": query
            }
        ]
    )
    email_content = model.choices[0].message.content
    print(f"Generated Email Content:\n{email_content}")
    print("Sending Email...")
    return {'STATUS': 'success', 'POST_CONTENT': email_content}

def build_dev_graph():
    graph = StateGraph(PostModuleState)

    graph.add_node("router", router)
    graph.add_node("linkdin_router", linkdin_router)
    graph.add_node("linkdin_user", linkdin_user)
    graph.add_node("linkdin_ai", linkdin_ai)
    graph.add_node("email_router", email_router)
    graph.add_node("email_user", email_user)
    graph.add_node("email_ai", email_ai)

    graph.add_edge(START, "router")
    graph.add_edge("router", "linkdin_router")
    graph.add_edge("linkdin_router", "linkdin_user")
    graph.add_edge("linkdin_router", "linkdin_ai")
    graph.add_edge("linkdin_user", END)
    graph.add_edge("linkdin_ai", END)
    graph.add_edge("router", "email_router")
    graph.add_edge("email_router", "email_user")
    graph.add_edge("email_router", "email_ai")
    graph.add_edge("email_user", END)
    graph.add_edge("email_ai", END)

    return graph.compile()


