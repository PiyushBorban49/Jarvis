"""
Twitter/X integration for posting and monitoring
"""
import os
import tweepy
from utils.logging_config import logger
from utils.error_handling import retry_with_backoff

class TwitterClient:
    def __init__(self):
        self.api_key = os.getenv("TWITTER_API_KEY")
        self.api_secret = os.getenv("TWITTER_API_SECRET")
        self.access_token = os.getenv("TWITTER_ACCESS_TOKEN")
        self.access_secret = os.getenv("TWITTER_ACCESS_SECRET")
        self.bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
        
        self.client = None
        self.api = None
        
        if all([self.api_key, self.api_secret, self.access_token, self.access_secret]):
            self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Twitter API"""
        try:
            # V2 Client
            self.client = tweepy.Client(
                bearer_token=self.bearer_token,
                consumer_key=self.api_key,
                consumer_secret=self.api_secret,
                access_token=self.access_token,
                access_token_secret=self.access_secret
            )
            
            # V1.1 API (for media upload)
            auth = tweepy.OAuth1UserHandler(
                self.api_key, self.api_secret,
                self.access_token, self.access_secret
            )
            self.api = tweepy.API(auth)
            
            logger.info("Twitter authenticated successfully")
        except Exception as e:
            logger.error(f"Twitter authentication error: {e}")
    
    @retry_with_backoff(max_retries=3)
    def post_tweet(self, text: str, image_path: str = None) -> dict:
        """Post a tweet"""
        if not self.client:
            return {"error": "Twitter not authenticated"}
        
        try:
            media_ids = []
            
            # Upload image if provided
            if image_path and self.api:
                media = self.api.media_upload(image_path)
                media_ids.append(media.media_id)
            
            # Post tweet
            response = self.client.create_tweet(
                text=text,
                media_ids=media_ids if media_ids else None
            )
            
            tweet_id = response.data['id']
            logger.info(f"Posted tweet: {tweet_id}")
            
            return {
                "status": "success",
                "tweet_id": tweet_id,
                "url": f"https://twitter.com/user/status/{tweet_id}"
            }
        except Exception as e:
            logger.error(f"Twitter post error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def get_mentions(self, max_results: int = 10) -> dict:
        """Get recent mentions"""
        if not self.client:
            return {"error": "Twitter not authenticated"}
        
        try:
            # Get authenticated user
            me = self.client.get_me()
            user_id = me.data.id
            
            # Get mentions
            mentions = self.client.get_users_mentions(
                id=user_id,
                max_results=max_results,
                tweet_fields=['created_at', 'author_id', 'text']
            )
            
            tweets = []
            if mentions.data:
                for tweet in mentions.data:
                    tweets.append({
                        "id": tweet.id,
                        "text": tweet.text,
                        "created_at": str(tweet.created_at),
                        "author_id": tweet.author_id
                    })
            
            return {"status": "success", "mentions": tweets}
        except Exception as e:
            logger.error(f"Twitter mentions error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def search_tweets(self, query: str, max_results: int = 10) -> dict:
        """Search tweets"""
        if not self.client:
            return {"error": "Twitter not authenticated"}
        
        try:
            tweets = self.client.search_recent_tweets(
                query=query,
                max_results=max_results,
                tweet_fields=['created_at', 'author_id', 'text', 'public_metrics']
            )
            
            results = []
            if tweets.data:
                for tweet in tweets.data:
                    results.append({
                        "id": tweet.id,
                        "text": tweet.text,
                        "created_at": str(tweet.created_at),
                        "likes": tweet.public_metrics['like_count'],
                        "retweets": tweet.public_metrics['retweet_count']
                    })
            
            return {"status": "success", "tweets": results}
        except Exception as e:
            logger.error(f"Twitter search error: {e}")
            return {"error": str(e)}

# Singleton
twitter_client = TwitterClient()
