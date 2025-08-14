import requests
from bs4 import BeautifulSoup
import re

def get_facebook_info(page_name):
    url = f"https://www.facebook.com/{page_name.strip()}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/115.0 Safari/537.36"
    }
    try:
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code != 200:
            return {
                "likes": "Unavailable",
                "followers": "Unavailable",
                "bio": "Unavailable"
            }
        html = response.text
        soup = BeautifulSoup(html, 'html.parser')

        # Try to extract likes and followers from meta tag or page
        likes = "Unavailable"
        followers = "Unavailable"
        bio = "Unavailable"

        # Facebook pages often have meta tags with likes/followers
        meta_tag = soup.find('meta', attrs={'name': 'description'})
        if meta_tag and meta_tag.get('content'):
            desc = meta_tag['content']
            likes_match = re.search(r"([\d,.]+) people like this", desc)
            followers_match = re.search(r"([\d,.]+) people follow this", desc)
            if likes_match:
                likes = likes_match.group(1)
            if followers_match:
                followers = followers_match.group(1)
            # Extract bio after the dash if present
            dash_split = desc.split(' - ', 1)
            if len(dash_split) == 2:
                bio = dash_split[1].strip()
            else:
                bio = desc.strip()

        return {
            "likes": likes,
            "followers": followers,
            "bio": bio
        }
    except Exception as e:
        print("Error:", e)
        return {
            "likes": "Unavailable",
            "followers": "Unavailable",
            "bio": "Unavailable"
        }
