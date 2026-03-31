from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import requests
import math
from datetime import date
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'ecoroute_secret_key_2024'

API_KEY = "eyJvcmciOiI1YjNjZTM1OTc4NTExMTAwMDFjZjYyNDgiLCJpZCI6ImM5MmUzYjI0NzhjZDQ3ZGZhMDRiOGU0ZjljYzhiOWM0IiwiaCI6Im11cm11cjY0In0="

AIRPORT_CITIES = {
    'agartala','agra','ahmedabad','aizawl','allahabad','amritsar','aurangabad',
    'bangalore','belgaum','bhopal','bhubaneswar','bilaspur','chandigarh','chennai',
    'coimbatore','dehradun','delhi','dhanbad','goa','guwahati','gwalior','hubli',
    'hyderabad','imphal','indore','itanagar','jabalpur','jaipur','jammu','jodhpur',
    'kanpur','kochi','kohima','kolkata','kozhikode','kurnool','leh','lucknow',
    'ludhiana','madurai','mangalore','mumbai','mysore','nagpur','nashik','panaji',
    'patna','port blair','pune','raipur','rajkot','ranchi','salem','shillong',
    'shimla','srinagar','surat','thanjavur','thiruvananthapuram','tiruchirappalli',
    'thoothukudi','udaipur','vadodara','varanasi','vijayawada','visakhapatnam'
}

METRO_CITIES = {
    'delhi','mumbai','bangalore','hyderabad','chennai','kolkata','kochi',
    'jaipur','lucknow','ahmedabad','nagpur','pune','agra','kanpur','surat','bhopal'
}

# ── TravelPlate: city-specific food data ──────────────────────────────────────
# Each entry: name, rating, food_type, carbon_kg, is_veg, category, timing
CITY_FOODS = {
    'chennai': [
        {'name': 'Saravana Bhavan', 'rating': 4.5, 'type': 'South Indian', 'carbon': 0.5, 'veg': True,  'category': 'Restaurant', 'near': 'Central Station'},
        {'name': 'Murugan Idli Shop', 'rating': 4.6, 'type': 'Idli/Dosa',  'carbon': 0.4, 'veg': True,  'category': 'Famous Chain', 'near': 'Airport/Station'},
        {'name': 'Karpagambal Mess',  'rating': 4.4, 'type': 'Chettinad', 'carbon': 1.2, 'veg': False, 'category': 'Local Mess',  'near': 'City Centre'},
        {'name': 'Rayar Mess',        'rating': 4.7, 'type': 'Filter Coffee & Tiffin', 'carbon': 0.3, 'veg': True, 'category': 'Heritage', 'near': 'Mylapore'},
        {'name': 'Junior Kuppanna',   'rating': 4.3, 'type': 'Kongu Cuisine', 'carbon': 1.5, 'veg': False, 'category': 'Restaurant', 'near': 'Anna Nagar'},
    ],
    'bangalore': [
        {'name': 'MTR (Mavalli Tiffin)', 'rating': 4.6, 'type': 'South Indian', 'carbon': 0.5, 'veg': True, 'category': 'Iconic', 'near': 'Lalbagh'},
        {'name': 'Vidyarthi Bhavan',     'rating': 4.7, 'type': 'Dosa',         'carbon': 0.4, 'veg': True, 'category': 'Heritage', 'near': 'Gandhi Bazaar'},
        {'name': 'Empire Restaurant',    'rating': 4.2, 'type': 'Biryani/Kebab', 'carbon': 1.8, 'veg': False, 'category': 'Chain', 'near': 'Brigade Road'},
        {'name': 'Koshy\'s',            'rating': 4.3, 'type': 'Continental',   'carbon': 1.0, 'veg': False, 'category': 'Heritage Cafe', 'near': 'St. Marks Road'},
        {'name': 'Brahmin\'s Coffee Bar','rating': 4.5, 'type': 'Filter Coffee', 'carbon': 0.2, 'veg': True, 'category': 'Iconic', 'near': 'Basavanagudi'},
    ],
    'mumbai': [
        {'name': 'Café Mondegar',    'rating': 4.3, 'type': 'Continental/Cafe', 'carbon': 0.9, 'veg': False, 'category': 'Iconic Cafe', 'near': 'Colaba'},
        {'name': 'Bademiya',         'rating': 4.4, 'type': 'Kebabs/Rolls',     'carbon': 1.6, 'veg': False, 'category': 'Street Food', 'near': 'Colaba'},
        {'name': 'Britannia & Co.',  'rating': 4.6, 'type': 'Parsi',            'carbon': 1.1, 'veg': False, 'category': 'Heritage',    'near': 'Ballard Estate'},
        {'name': 'Kyani & Co.',      'rating': 4.4, 'type': 'Irani Cafe',       'carbon': 0.7, 'veg': False, 'category': 'Heritage',    'near': 'Marine Lines'},
        {'name': 'Shree Thaker Bhojanalay','rating': 4.7, 'type': 'Gujarati Thali','carbon': 0.5, 'veg': True, 'category': 'Thali', 'near': 'Kalbadevi'},
    ],
    'delhi': [
        {'name': 'Karim\'s',         'rating': 4.5, 'type': 'Mughlai/Kebabs',  'carbon': 1.9, 'veg': False, 'category': 'Iconic',     'near': 'Jama Masjid'},
        {'name': 'Paranthe Wali Gali','rating': 4.3, 'type': 'Stuffed Paratha', 'carbon': 0.7, 'veg': True,  'category': 'Street Food', 'near': 'Old Delhi'},
        {'name': 'Natraj Dahi Bhalla','rating': 4.6, 'type': 'Chaat',           'carbon': 0.4, 'veg': True,  'category': 'Street',      'near': 'Chandni Chowk'},
        {'name': 'Sita Ram Diwan Chand','rating':4.5, 'type': 'Chole Bhature',  'carbon': 0.8, 'veg': True,  'category': 'Famous',      'near': 'Paharganj'},
        {'name': 'Indian Accent',    'rating': 4.8, 'type': 'Modern Indian',    'carbon': 1.3, 'veg': False, 'category': 'Fine Dining', 'near': 'Lodhi Road'},
    ],
    'hyderabad': [
        {'name': 'Paradise Restaurant', 'rating': 4.4, 'type': 'Hyderabadi Biryani', 'carbon': 1.9, 'veg': False, 'category': 'Iconic Chain', 'near': 'Secunderabad'},
        {'name': 'Café Bahar',          'rating': 4.3, 'type': 'Haleem/Biryani',     'carbon': 1.7, 'veg': False, 'category': 'Local',       'near': 'Himayatnagar'},
        {'name': 'Chutneys',            'rating': 4.5, 'type': 'South Indian',        'carbon': 0.5, 'veg': True,  'category': 'Chain',       'near': 'Banjara Hills'},
        {'name': 'Shah Ghouse Café',    'rating': 4.4, 'type': 'Biryani/Kebabs',     'carbon': 1.8, 'veg': False, 'category': 'Famous',      'near': 'Tolichowki'},
        {'name': 'Govind Dosa',         'rating': 4.6, 'type': 'Dosa/South Indian',  'carbon': 0.4, 'veg': True,  'category': 'Street',      'near': 'Charminar'},
    ],
    'kolkata': [
        {'name': 'Peter Cat',         'rating': 4.4, 'type': 'Continental',        'carbon': 1.2, 'veg': False, 'category': 'Iconic',     'near': 'Park Street'},
        {'name': 'Kewpies',           'rating': 4.5, 'type': 'Bengali',            'carbon': 1.0, 'veg': False, 'category': 'Heritage',   'near': 'Elgin Road'},
        {'name': 'Anadi Cabin',       'rating': 4.3, 'type': 'Bengali Thali',     'carbon': 0.9, 'veg': False, 'category': 'Local',      'near': 'College Street'},
        {'name': 'Flurys',            'rating': 4.4, 'type': 'Bakery/Cafe',       'carbon': 0.6, 'veg': False, 'category': 'Heritage Cafe','near': 'Park Street'},
        {'name': 'Maharaja Restaurant','rating':4.3, 'type': 'North Indian Veg', 'carbon': 0.6, 'veg': True,  'category': 'Vegetarian', 'near': 'Shyambazar'},
    ],
    'pune': [
        {'name': 'Vaishali Restaurant', 'rating': 4.5, 'type': 'South Indian', 'carbon': 0.5, 'veg': True,  'category': 'Iconic',   'near': 'FC Road'},
        {'name': 'Durvankur',           'rating': 4.4, 'type': 'Maharashtrian', 'carbon': 0.7, 'veg': True,  'category': 'Heritage', 'near': 'Narayan Peth'},
        {'name': 'Kayani Bakery',       'rating': 4.6, 'type': 'Irani Bakery',  'carbon': 0.4, 'veg': False, 'category': 'Iconic',   'near': 'Camp'},
        {'name': 'Bedekar Misal',       'rating': 4.7, 'type': 'Misal Pav',     'carbon': 0.5, 'veg': True,  'category': 'Famous',   'near': 'Narayan Peth'},
        {'name': 'Spice Garden',        'rating': 4.3, 'type': 'Pan-Indian',    'carbon': 1.0, 'veg': False, 'category': 'Restaurant','near': 'Koregaon Park'},
    ],
    'jaipur': [
        {'name': 'Laxmi Mishtan Bhandar','rating':4.5,'type': 'Rajasthani Sweets','carbon':0.5,'veg':True, 'category':'Iconic', 'near':'Johari Bazaar'},
        {'name': 'Rawat Mishtan Bhandar','rating':4.6,'type': 'Kachori/Pyaaz Kachori','carbon':0.6,'veg':True,'category':'Street','near':'Station Road'},
        {'name': 'Handi Restaurant',    'rating': 4.3, 'type': 'Rajasthani Thali', 'carbon': 0.8, 'veg': True, 'category': 'Thali', 'near': 'Mirza Ismail Road'},
        {'name': 'Peacock Rooftop',     'rating': 4.4, 'type': 'Rajasthani/Indian','carbon': 1.0, 'veg': False,'category': 'Restaurant','near':'Hawa Mahal'},
        {'name': 'Suvarna Mahal',       'rating': 4.7, 'type': 'Royal Rajasthani', 'carbon': 1.4, 'veg': False,'category': 'Fine Dining','near':'Rambagh'},
    ],
    'kochi': [
        {'name': 'Dhe Puttu',         'rating': 4.5, 'type': 'Kerala Puttu/Curry', 'carbon': 0.6, 'veg': False, 'category': 'Local', 'near': 'Fort Kochi'},
        {'name': 'Kayees Rahmathulla','rating': 4.6, 'type': 'Kerala Biryani',     'carbon': 1.6, 'veg': False, 'category': 'Famous', 'near': 'Mattancherry'},
        {'name': 'Shri Krishna Cafe', 'rating': 4.4, 'type': 'South Indian Veg',  'carbon': 0.4, 'veg': True,  'category': 'Chain',  'near': 'MG Road'},
        {'name': 'Fort House Restaurant','rating':4.3,'type':'Seafood/Kerala',     'carbon': 1.3, 'veg': False, 'category': 'Restaurant','near':'Fort Kochi'},
        {'name': 'Pai Brothers',      'rating': 4.2, 'type': 'Udupi/South Indian','carbon': 0.4, 'veg': True,  'category': 'Veg',    'near': 'Ernakulam'},
    ],
    'ahmedabad': [
        {'name': 'Agashiye',          'rating': 4.7, 'type': 'Gujarati Thali',  'carbon': 0.5, 'veg': True, 'category': 'Rooftop Fine Dining','near':'Teen Darwaza'},
        {'name': 'Gordhan Thal',      'rating': 4.5, 'type': 'Gujarati Thali',  'carbon': 0.5, 'veg': True, 'category': 'Thali',    'near':'CG Road'},
        {'name': 'Manek Chowk',       'rating': 4.4, 'type': 'Street Food',     'carbon': 0.6, 'veg': True, 'category': 'Night Market','near':'Old City'},
        {'name': 'Vishalla',          'rating': 4.6, 'type': 'Rural Gujarati',  'carbon': 0.5, 'veg': True, 'category': 'Heritage Village','near':'Vasna'},
        {'name': 'Chandravilas',      'rating': 4.4, 'type': 'Fafda/Jalebi',   'carbon': 0.4, 'veg': True, 'category': 'Breakfast','near':'Manek Chowk'},
    ],
    'lucknow': [
        {'name': 'Tunday Kababi',      'rating': 4.6, 'type': 'Galouti Kebab',  'carbon': 1.5, 'veg': False, 'category': 'Iconic',   'near': 'Aminabad'},
        {'name': 'Rahim\'s Nihari',    'rating': 4.5, 'type': 'Nihari/Biryani', 'carbon': 1.8, 'veg': False, 'category': 'Heritage', 'near': 'Chowk'},
        {'name': 'Royal Cafe',         'rating': 4.3, 'type': 'Awadhi',         'carbon': 1.2, 'veg': False, 'category': 'Famous',   'near': 'Hazratganj'},
        {'name': 'Bajpai Kachori',     'rating': 4.5, 'type': 'Kachori/Chai',   'carbon': 0.5, 'veg': True,  'category': 'Street',   'near': 'Hazratganj'},
        {'name': 'Shree Lassi Corner', 'rating': 4.4, 'type': 'Lassi/Sweets',   'carbon': 0.3, 'veg': True,  'category': 'Beverage', 'near': 'Aminabad'},
    ],
    'coimbatore': [
        {'name': 'Annapoorna Restaurant','rating':4.6,'type':'South Indian',     'carbon': 0.4, 'veg': True,  'category': 'Iconic Chain','near':'RS Puram'},
        {'name': 'Arya Bhavan',         'rating': 4.4, 'type': 'Veg Tamil',     'carbon': 0.4, 'veg': True,  'category': 'Heritage',  'near': 'Town Hall'},
        {'name': 'Sree Annapoorna',     'rating': 4.5, 'type': 'Kongu Cuisine', 'carbon': 0.5, 'veg': True,  'category': 'Local',     'near': 'Gandhipuram'},
        {'name': 'Hotel Shree Shakti',  'rating': 4.3, 'type': 'Meals/Tiffin',  'carbon': 0.4, 'veg': True,  'category': 'Mess',      'near': 'Ukkadam'},
        {'name': 'Hot Chips',           'rating': 4.2, 'type': 'Snacks/Fast Food','carbon':0.6, 'veg': True,  'category': 'Chain',     'near': 'DB Road'},
    ],
}

# Default foods for cities not in the list
DEFAULT_FOODS = [
    {'name': 'Local Dhaba',          'rating': 4.0, 'type': 'North Indian',    'carbon': 1.0, 'veg': False, 'category': 'Dhaba',    'near': 'Highway'},
    {'name': 'Railway Station Meals', 'rating': 3.8, 'type': 'Veg Thali',     'carbon': 0.5, 'veg': True,  'category': 'Station',  'near': 'Railway Station'},
    {'name': 'Udupi Restaurant',     'rating': 4.1, 'type': 'South Indian Veg','carbon': 0.4, 'veg': True,  'category': 'Veg',      'near': 'City Centre'},
    {'name': 'Haldiram\'s',          'rating': 4.2, 'type': 'Snacks/Sweets',  'carbon': 0.5, 'veg': True,  'category': 'Chain',    'near': 'Market'},
    {'name': 'Local Biryani House',  'rating': 4.0, 'type': 'Biryani',        'carbon': 1.7, 'veg': False, 'category': 'Local',    'near': 'City Centre'},
]

# General carbon data for food types (used as fallback)
FOOD_CARBON = {
    'Veg Thali': 0.5, 'Non-Veg Thali': 2.1, 'Burger': 2.5,
    'Pizza Slice': 1.8, 'Salad': 0.3, 'Biryani': 1.9,
    'Sandwich': 0.8, 'Packaged Snacks': 1.2,
    'South Indian Meal': 0.6, 'Street Food': 0.7
}

def get_city_foods(city_name):
    key = city_name.strip().lower()
    return CITY_FOODS.get(key, DEFAULT_FOODS)

def has_airport(city):
    return city.strip().lower() in AIRPORT_CITIES

def has_metro(city):
    return city.strip().lower() in METRO_CITIES

def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        phone TEXT,
        city TEXT,
        bio TEXT,
        joined_date TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS emission_factors (
        id INTEGER PRIMARY KEY,
        transport TEXT,
        co2_per_km REAL,
        cost_per_km REAL,
        time_per_km REAL,
        description TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS trips (
        id INTEGER PRIMARY KEY,
        user_id INTEGER,
        user_name TEXT,
        source TEXT,
        destination TEXT,
        transport TEXT,
        carbon_kg REAL,
        cost INTEGER,
        distance_km REAL,
        date TEXT
    )''')
    factors = [
        (1,'Flight',255,6.5,0.1,'Fastest but highest carbon emission'),
        (2,'Train',41,1.5,1.0,'Low carbon and affordable'),
        (3,'Bus',105,0.8,1.2,'Budget friendly with moderate emissions'),
        (4,'Car',192,3.0,0.8,'Convenient but high carbon'),
        (5,'Electric Car',25,2.5,0.8,'Low carbon modern alternative to petrol car'),
        (6,'Electric Bus',30,0.6,1.2,'Greener public transport option'),
        (7,'Hybrid Car',92,2.8,0.8,'Fuel and electric combined — moderate carbon'),
        (8,'Metro/Rapid Rail',15,1.0,0.9,'Cleanest urban transport option'),
    ]
    for f in factors:
        c.execute('INSERT OR IGNORE INTO emission_factors VALUES (?,?,?,?,?,?)', f)
    conn.commit()
    conn.close()

def get_coordinates(city_name):
    url = "https://api.openrouteservice.org/geocode/search"
    params = {'api_key': API_KEY, 'text': city_name + ', India', 'size': 1}
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if data['features']:
            coords = data['features'][0]['geometry']['coordinates']
            return coords[0], coords[1]
    except:
        pass
    return None, None

def get_real_distance(source, destination):
    src_lon, src_lat = get_coordinates(source)
    dst_lon, dst_lat = get_coordinates(destination)
    if not src_lon or not dst_lon:
        return None, None, None
    lat1, lon1 = math.radians(src_lat), math.radians(src_lon)
    lat2, lon2 = math.radians(dst_lat), math.radians(dst_lon)
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    straight_distance = round(6371 * 2 * math.asin(math.sqrt(a)), 1)
    url = "https://api.openrouteservice.org/v2/directions/driving-car"
    headers = {'Authorization': API_KEY}
    body = {'coordinates': [[src_lon, src_lat], [dst_lon, dst_lat]]}
    try:
        response = requests.post(url, json=body, headers=headers, timeout=10)
        data = response.json()
        road_distance = round(data['routes'][0]['summary']['distance'] / 1000, 1)
    except:
        road_distance = round(straight_distance * 1.3, 1)
    train_distance = round(straight_distance * 1.2, 1)
    return straight_distance, road_distance, train_distance

def get_emission_factors():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('SELECT transport, co2_per_km, cost_per_km, time_per_km, description FROM emission_factors')
    rows = c.fetchall()
    conn.close()
    return rows

def get_eco_score(carbon):
    if carbon < 20:
        return '🟢 Green', '#2e7d32', '#e8f5e9'
    elif carbon < 100:
        return '🟡 Moderate', '#f57f17', '#fffde7'
    else:
        return '🔴 High Impact', '#c62828', '#ffebee'

def get_transport_icon(transport):
    icons = {
        'Flight':'✈️','Train':'🚆','Bus':'🚌','Car':'🚗',
        'Electric Car':'⚡🚗','Electric Bus':'⚡🚌',
        'Hybrid Car':'🔋🚗','Metro/Rapid Rail':'🚇'
    }
    return icons.get(transport, '🚗')

def calculate_results(straight_distance, road_distance, train_distance, mood, source, destination):
    factors = get_emission_factors()
    results = []
    flight_available = has_airport(source) and has_airport(destination)
    metro_available  = has_metro(source) and has_metro(destination)
    for transport, co2_per_km, cost_per_km, time_per_km, description in factors:
        if transport == 'Flight' and not flight_available:
            continue
        if transport == 'Metro/Rapid Rail' and not metro_available:
            continue
        if transport == 'Flight':
            distance = straight_distance
        elif transport in ['Train','Metro/Rapid Rail']:
            distance = train_distance
        else:
            distance = road_distance
        carbon = round((distance * co2_per_km) / 1000, 2)
        cost   = round(distance * cost_per_km)
        time_mins = round(distance * time_per_km)
        hours, mins = time_mins // 60, time_mins % 60
        time_str = f"{hours}h {mins}m" if hours > 0 else f"{mins}m"
        score_label, score_color, score_bg = get_eco_score(carbon)
        trees = round(carbon / 21.7, 1)
        results.append({
            'transport': transport, 'icon': get_transport_icon(transport),
            'carbon': carbon, 'cost': cost, 'time': time_str,
            'time_mins': time_mins, 'score_label': score_label,
            'score_color': score_color, 'score_bg': score_bg,
            'trees': trees, 'description': description, 'distance': distance
        })
    if mood == 'greenest':
        results.sort(key=lambda x: x['carbon'])
    elif mood == 'cheapest':
        results.sort(key=lambda x: x['cost'])
    elif mood == 'fastest':
        results.sort(key=lambda x: x['time_mins'])
    elif mood == 'scenic':
        scenic_order = ['Metro/Rapid Rail','Train','Electric Bus','Bus','Hybrid Car','Electric Car','Car','Flight']
        results.sort(key=lambda x: scenic_order.index(x['transport']) if x['transport'] in scenic_order else 99)
    return results

def carbon_arbitrage(straight_distance, road_distance, train_distance, source, destination):
    flight_carbon = round((straight_distance * 255) / 1000, 2)
    flight_cost   = round(straight_distance * 6.5)
    train_carbon  = round((train_distance * 41) / 1000, 2)
    train_cost    = round(train_distance * 1.5)
    bus_carbon    = round((road_distance * 105) / 1000, 2)
    bus_cost      = round(road_distance * 0.8)
    ecar_carbon   = round((road_distance * 25) / 1000, 2)
    ecar_cost     = round(road_distance * 2.5)
    options = []
    if has_airport(source) and has_airport(destination):
        c1_carbon = round(bus_carbon * 0.4 + train_carbon * 0.6, 2)
        c1_cost   = round(bus_cost * 0.4 + train_cost * 0.6)
        if c1_carbon < flight_carbon and c1_cost < flight_cost:
            options.append({'combo':'Bus + Train','icon':'🚌➕🚆','carbon':c1_carbon,'cost':c1_cost,'vs':'Flight',
                'saving_carbon':round(flight_carbon-c1_carbon,2),'saving_cost':round(flight_cost-c1_cost),
                'saving_pct':round((flight_carbon-c1_carbon)/flight_carbon*100)})
        c2_carbon = round(ecar_carbon * 0.3 + train_carbon * 0.7, 2)
        c2_cost   = round(ecar_cost * 0.3 + train_cost * 0.7)
        if c2_carbon < flight_carbon:
            options.append({'combo':'Electric Car + Train','icon':'⚡🚗➕🚆','carbon':c2_carbon,'cost':c2_cost,'vs':'Flight',
                'saving_carbon':round(flight_carbon-c2_carbon,2),'saving_cost':max(round(flight_cost-c2_cost),0),
                'saving_pct':round((flight_carbon-c2_carbon)/flight_carbon*100)})
    return options

def ghost_routes(straight_distance, road_distance, train_distance, source, destination):
    ghosts = []
    ebus_carbon   = round((road_distance * 30) / 1000, 2)
    ebus_cost     = round(road_distance * 0.6)
    flight_carbon = round((straight_distance * 255) / 1000, 2) if has_airport(source) and has_airport(destination) else None
    if flight_carbon and ebus_carbon < flight_carbon * 0.4:
        ghosts.append({'route':'Electric Bus entire route','icon':'⚡🚌','carbon':ebus_carbon,'cost':ebus_cost,
            'saving_pct':round((flight_carbon-ebus_carbon)/flight_carbon*100),
            'why':'Electric buses on this route cut emissions by over 60% vs flying'})
    metro_carbon = round((train_distance*0.3*15 + train_distance*0.7*41)/1000, 2)
    metro_cost   = round(train_distance*0.3*1.0 + train_distance*0.7*1.5)
    if has_metro(source) and has_metro(destination):
        ghosts.append({'route':'Metro + Train combo','icon':'🚇➕🚆','carbon':metro_carbon,'cost':metro_cost,
            'saving_pct':45,'why':'Metro connection at both ends + intercity train is the hidden green route'})
    ecar_train_carbon = round((road_distance*0.2*25 + train_distance*0.8*41)/1000, 2)
    ecar_train_cost   = round(road_distance*0.2*2.5 + train_distance*0.8*1.5)
    ghosts.append({'route':'Electric Car to station + Train','icon':'⚡🚗➕🚆','carbon':ecar_train_carbon,
        'cost':ecar_train_cost,'saving_pct':38,
        'why':'Drive electric to nearest station, take train — almost zero carbon last mile'})
    return ghosts

# ─── AUTH ──────────────────────────────────────────────────

@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        name     = request.form['name']
        email    = request.form['email']
        password = generate_password_hash(request.form['password'])
        phone    = request.form.get('phone','')
        city     = request.form.get('city','')
        joined   = str(date.today())
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        try:
            c.execute('INSERT INTO users (name,email,password,phone,city,bio,joined_date) VALUES (?,?,?,?,?,?,?)',
                      (name,email,password,phone,city,'',joined))
            conn.commit()
            user_id = c.lastrowid
            conn.close()
            session['user_id']    = user_id
            session['user_name']  = name
            session['user_email'] = email
            return redirect(url_for('index'))
        except:
            conn.close()
            return render_template('signup.html', error='Email already exists. Please login.')
    return render_template('signup.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email    = request.form['email']
        password = request.form['password']
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute('SELECT * FROM users WHERE email=?', (email,))
        user = c.fetchone()
        conn.close()
        if user and check_password_hash(user[3], password):
            session['user_id']    = user[0]
            session['user_name']  = user[1]
            session['user_email'] = user[2]
            return redirect(url_for('index'))
        return render_template('login.html', error='Invalid email or password.')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE id=?', (session['user_id'],))
    user = c.fetchone()
    c.execute('SELECT * FROM trips WHERE user_id=? ORDER BY date DESC', (session['user_id'],))
    rows = c.fetchall()
    c.execute('SELECT user_name, ROUND(SUM(carbon_kg),2) FROM trips GROUP BY user_id ORDER BY SUM(carbon_kg) ASC')
    all_users = c.fetchall()
    conn.close()
    trips = [{'source':r[3],'destination':r[4],'transport':r[5],'carbon_kg':r[6],
              'cost':r[7],'distance_km':r[8],'date':r[9],'icon':get_transport_icon(r[5])} for r in rows]
    total_carbon = round(sum(t['carbon_kg'] for t in trips), 2)
    total_cost   = sum(t['cost'] for t in trips)
    total_trees  = round(total_carbon / 21.7, 1)
    rank = next((i+1 for i,u in enumerate(all_users) if u[0]==session['user_name']), '-')
    return render_template('profile.html', user=user, trips=trips,
        total_carbon=total_carbon, total_cost=total_cost,
        total_trees=total_trees, rank=rank, total_users=len(all_users))

@app.route('/edit_profile', methods=['GET','POST'])
def edit_profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    if request.method == 'POST':
        name  = request.form['name']
        phone = request.form.get('phone','')
        city  = request.form.get('city','')
        bio   = request.form.get('bio','')
        c.execute('UPDATE users SET name=?,phone=?,city=?,bio=? WHERE id=?',
                  (name,phone,city,bio,session['user_id']))
        conn.commit()
        session['user_name'] = name
        conn.close()
        return redirect(url_for('profile'))
    c.execute('SELECT * FROM users WHERE id=?', (session['user_id'],))
    user = c.fetchone()
    conn.close()
    return render_template('edit_profile.html', user=user)

# ─── MAIN ROUTES ───────────────────────────────────────────

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')

@app.route('/results', methods=['POST'])
def results():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    source      = request.form['source']
    destination = request.form['destination']
    mood        = request.form['mood']
    straight_distance, road_distance, train_distance = get_real_distance(source, destination)
    if not straight_distance:
        return render_template('index.html', error="Could not find route. Please check city names.")
    results_list     = calculate_results(straight_distance, road_distance, train_distance, mood, source, destination)
    best             = results_list[0]
    flight_available = has_airport(source) and has_airport(destination)
    metro_available  = has_metro(source) and has_metro(destination)
    arbitrage        = carbon_arbitrage(straight_distance, road_distance, train_distance, source, destination)
    ghosts           = ghost_routes(straight_distance, road_distance, train_distance, source, destination)
    return render_template('results.html',
        user_name=session['user_name'], source=source, destination=destination,
        straight_distance=straight_distance, road_distance=road_distance,
        train_distance=train_distance, mood=mood, results=results_list,
        best=best, flight_available=flight_available, metro_available=metro_available,
        arbitrage=arbitrage, ghosts=ghosts)

@app.route('/save_trip', methods=['POST'])
def save_trip():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('INSERT INTO trips (user_id,user_name,source,destination,transport,carbon_kg,cost,distance_km,date) VALUES (?,?,?,?,?,?,?,?,?)',
              (session['user_id'], session['user_name'],
               request.form['source'], request.form['destination'],
               request.form['transport'], request.form['carbon'],
               request.form['cost'], request.form['distance'], str(date.today())))
    conn.commit()
    conn.close()
    return redirect(url_for('diary'))

@app.route('/diary')
def diary():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('SELECT * FROM trips WHERE user_id=? ORDER BY date DESC', (session['user_id'],))
    rows = c.fetchall()
    conn.close()
    trips = [{'source':r[3],'destination':r[4],'transport':r[5],'carbon_kg':r[6],
              'cost':r[7],'distance_km':r[8],'date':r[9],'icon':get_transport_icon(r[5])} for r in rows]
    total_carbon = round(sum(t['carbon_kg'] for t in trips), 2)
    total_cost   = sum(t['cost'] for t in trips)
    total_trees  = round(total_carbon / 21.7, 1)
    return render_template('diary.html', user=session['user_name'], trips=trips,
        total_carbon=total_carbon, total_cost=total_cost, total_trees=total_trees)

@app.route('/leaderboard')
def leaderboard():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''SELECT user_name, ROUND(SUM(carbon_kg),2) as total_carbon, COUNT(*) as trips
                 FROM trips GROUP BY user_id ORDER BY total_carbon ASC''')
    rows = c.fetchall()
    conn.close()
    leaders = [{'user_name':r[0],'total_carbon':r[1],'trips':r[2]} for r in rows]
    return render_template('leaderboard.html', leaders=leaders)

@app.route('/dashboard')
def dashboard():
    
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('SELECT * FROM trips WHERE user_id=? ORDER BY date DESC', (session['user_id'],))
    rows = c.fetchall()
    c.execute('SELECT user_name, ROUND(SUM(carbon_kg),2) FROM trips GROUP BY user_id ORDER BY SUM(carbon_kg) ASC')
    all_users = c.fetchall()
    conn.close()

    trips = [{'source':r[3],'destination':r[4],'transport':r[5],'carbon_kg':r[6],
              'cost':r[7],'distance_km':r[8],'date':r[9],'icon':get_transport_icon(r[5])} for r in rows]

    total_carbon   = round(sum(t['carbon_kg'] for t in trips), 2)
    total_cost     = sum(t['cost'] for t in trips)
    total_trees    = round(total_carbon / 21.7, 1)
    total_distance = round(sum(t['distance_km'] for t in trips), 1)

    # ── FIX: use int/float only — no Undefined types ──
    flight_carbon = round(sum(float(t['distance_km']) * 255 / 1000 for t in trips), 2)
    carbon_saved  = round(flight_carbon - total_carbon, 2)
    money_saved   = round(sum(float(t['distance_km']) * 6.5 for t in trips) - total_cost, 2)

    # ── FIX: always return plain dict with int values ──
    transport_counts = {}
    for t in trips:
        key = str(t['transport'])
        transport_counts[key] = transport_counts.get(key, 0) + 1

    date_carbon = {}
    for t in trips:
        key = str(t['date'])
        date_carbon[key] = round(date_carbon.get(key, 0) + float(t['carbon_kg']), 2)

    rank = next((i+1 for i,u in enumerate(all_users) if u[0]==session['user_name']), 1)

    return render_template('dashboard.html',
        trips=trips,
        total_carbon=total_carbon,
        total_cost=int(total_cost),
        total_trees=total_trees,
        total_distance=total_distance,
        carbon_saved=max(carbon_saved, 0),
        money_saved=max(money_saved, 0),
        transport_counts=transport_counts,
        date_carbon=date_carbon,
        rank=rank,
        total_users=len(all_users)
    )

@app.route('/multicity', methods=['GET','POST'])
def multicity():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        cities_raw = request.form['cities']
        cities = [c.strip() for c in cities_raw.split(',') if c.strip()]
        if len(cities) < 2:
            return render_template('multicity.html', error='Please enter at least 2 cities.')
        legs=[]; tc_green=0; tc_cheap=0; cost_green=0; cost_cheap=0; td=0; error=None
        for i in range(len(cities)-1):
            src,dst = cities[i],cities[i+1]
            straight,road,train = get_real_distance(src,dst)
            if not straight:
                error = f"Could not find route between {src} and {dst}"; break
            train_c=round((train*41)/1000,2); train_cost=round(train*1.5)
            ebus_c=round((road*30)/1000,2);   ebus_cost=round(road*0.6)
            green_t='Train'; g_c=train_c; g_cost=train_cost
            if ebus_c < g_c:
                green_t='Electric Bus'; g_c=ebus_c; g_cost=ebus_cost
            cheap_t='Electric Bus'; ch_c=ebus_c; ch_cost=ebus_cost
            if train_cost < ch_cost:
                cheap_t='Train'; ch_c=train_c; ch_cost=train_cost
            legs.append({'from':src,'to':dst,'distance':road,
                'green_transport':green_t,'green_carbon':g_c,'green_cost':g_cost,
                'cheap_transport':cheap_t,'cheap_carbon':ch_c,'cheap_cost':ch_cost,
                'green_icon':get_transport_icon(green_t),'cheap_icon':get_transport_icon(cheap_t)})
            tc_green+=g_c; tc_cheap+=ch_c; cost_green+=g_cost; cost_cheap+=ch_cost; td+=road
        if error:
            return render_template('multicity.html', error=error)
        fc=round(td*255/1000,2)
        return render_template('multicity.html', legs=legs, cities=cities,
            total_carbon_green=round(tc_green,2), total_carbon_cheap=round(tc_cheap,2),
            total_cost_green=round(cost_green), total_cost_cheap=round(cost_cheap),
            total_distance=round(td,1),
            carbon_saved_green=max(round(fc-tc_green,2),0),
            carbon_saved_cheap=max(round(fc-tc_cheap,2),0))
    return render_template('multicity.html')

@app.route('/ghostroute', methods=['GET','POST'])
def ghostroute():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        source,destination = request.form['source'],request.form['destination']
        straight,road,train = get_real_distance(source,destination)
        if not straight:
            return render_template('ghostroute.html', error='Could not find route.')
        ghosts    = ghost_routes(straight,road,train,source,destination)
        arbitrage = carbon_arbitrage(straight,road,train,source,destination)
        flight_carbon = round((straight*255)/1000,2) if has_airport(source) and has_airport(destination) else None
        return render_template('ghostroute.html', source=source, destination=destination,
            ghosts=ghosts, arbitrage=arbitrage, flight_carbon=flight_carbon,
            straight=straight, road=road, train=train)
    return render_template('ghostroute.html')

@app.route('/travelplate', methods=['GET','POST'])
def travelplate():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        action      = request.form.get('action', 'find_food')
        source      = request.form['source']
        destination = request.form['destination']
        transport   = request.form['transport']
        # Which meals were ticked (list of food names from source city)
        selected_meal_names = request.form.getlist('meals')

        straight, road, train = get_real_distance(source, destination)
        if not straight:
            src_foods  = get_city_foods(source)
            dest_foods = get_city_foods(destination)
            return render_template('travelplate.html',
                src_foods=src_foods, dest_foods=dest_foods,
                source=source, destination=destination,
                error='Could not find route. Please check city names.')

        # Travel carbon
        if transport == 'Flight':
            distance, co2_rate = straight, 255
        elif transport in ['Train','Metro/Rapid Rail']:
            distance, co2_rate = train, 41
        else:
            distance, co2_rate = road, 105
        travel_carbon = round((distance * co2_rate) / 1000, 2)

        if transport == 'Flight':
            st_type = 'Airport'
        elif transport in ['Train','Metro/Rapid Rail']:
            st_type = 'Railway Station'
        elif transport == 'Bus':
            st_type = 'Bus Stop'
        else:
            st_type = 'Highway Stop'

        # Source city foods (Before Trip)
        src_foods = []
        raw_src = sorted(get_city_foods(source), key=lambda x: (not x['veg'], x['carbon']))
        for i, f in enumerate(raw_src):
            fc = f.copy()
            fc['distance'] = f"{(i % 4) * 2 + 2} min walk"
            fc['near'] = f"Near {source} {st_type}"
            src_foods.append(fc)

        # Destination city foods (During Trip / Arrival)
        dest_foods = []
        raw_dest = sorted(get_city_foods(destination), key=lambda x: (not x['veg'], x['carbon']))
        for i, f in enumerate(raw_dest):
            fc = f.copy()
            fc['distance'] = f"{(i % 3) * 3 + 1} min walk"
            fc['near'] = "Local Area"
            dest_foods.append(fc)

        if action == 'find_food':
            # Only show food items, no totals yet
            return render_template('travelplate.html',
                src_foods=src_foods, dest_foods=dest_foods,
                source=source, destination=destination,
                transport=transport)
        else:
            # Action handles calculation
            # Selected meal carbon
            all_foods_map = {f['name']: f for f in src_foods + dest_foods}
            selected_meals = [all_foods_map[n] for n in selected_meal_names if n in all_foods_map]
            food_carbon  = round(sum(m['carbon'] for m in selected_meals), 2)
            total_carbon = round(travel_carbon + food_carbon, 2)

            # Greenest alternatives (top 3 veg/low carbon from both cities)
            all_foods = src_foods + dest_foods
            green_meals = sorted([f for f in all_foods if f['veg']], key=lambda x: x['carbon'])[:3]
            green_carbon = round(sum(m['carbon'] for m in green_meals[:len(selected_meals) or 1]), 2)
            savings = round(food_carbon - green_carbon, 2)

            return render_template('travelplate.html',
                source=source, destination=destination,
                transport=transport,
                selected_meals=selected_meals,
                travel_carbon=travel_carbon,
                food_carbon=food_carbon,
                total_carbon=total_carbon,
                green_meals=green_meals,
                savings=max(savings, 0),
                distance=distance
            )

    # GET — just show form with source city from profile or blank
    # GET — just show form with source city from profile or blank
    user_city = session.get('user_city', '')
    # User requested: DO NOT show foods until a route is searched
    return render_template('travelplate.html', src_foods=[], dest_foods=[], source=user_city)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)