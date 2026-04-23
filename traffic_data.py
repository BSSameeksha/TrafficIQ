# traffic_data.py
import requests
import time
from dotenv import load_dotenv
import os

load_dotenv()
API_KEY = os.getenv("TOMTOM_API_KEY", "ebKARoj8Xm6vf7TEtU7GTMdRkc5oy6eD")

# --- Key road segments per city (lat, lon, label) ---
CITY_SEGMENTS = {
    # ── METRO TIER 1 ──────────────────────────────────────────
    "Delhi": [
        (28.6139, 77.2090, "Connaught Place"),
        (28.5355, 77.3910, "Noida Link Road"),
        (28.6562, 77.2410, "GTK Road"),
        (28.5244, 77.1855, "NH-48 Gurgaon"),
        (28.6304, 77.2177, "ITO Bridge"),
    ],
    "Mumbai": [
        (19.0760, 72.8777, "Bandra-Kurla Complex"),
        (19.1136, 72.8697, "Western Express Highway"),
        (18.9667, 72.8333, "Eastern Freeway"),
        (19.0330, 72.8650, "Sion-Panvel Highway"),
        (19.1197, 72.9050, "Jogeshwari-Vikhroli Link"),
    ],
    "Bengaluru": [
        (12.9716, 77.5946, "MG Road"),
        (12.9352, 77.6245, "Outer Ring Road"),
        (13.0358, 77.5970, "Hebbal Flyover"),
        (12.9010, 77.5980, "Electronic City"),
        (12.9698, 77.7499, "Whitefield Road"),
    ],
    "Hyderabad": [
        (17.3850, 78.4867, "Hitech City"),
        (17.4400, 78.4983, "Begumpet"),
        (17.3616, 78.4747, "PVNR Expressway"),
        (17.4156, 78.4983, "Ameerpet"),
        (17.4947, 78.3996, "Outer Ring Road"),
    ],
    "Chennai": [
        (13.0827, 80.2707, "Anna Salai"),
        (13.0569, 80.2425, "Kathipara Junction"),
        (12.9941, 80.1709, "Old Mahabalipuram Road"),
        (13.1067, 80.2206, "Poonamallee High Road"),
        (13.0359, 80.2619, "Rajiv Gandhi Salai"),
    ],
    "Kolkata": [
        (22.5726, 88.3639, "Esplanade"),
        (22.5958, 88.3697, "Ultadanga Connector"),
        (22.5200, 88.3800, "EM Bypass"),
        (22.6500, 88.4300, "VIP Road"),
        (22.5400, 88.3400, "Park Street"),
    ],
    "Pune": [
        (18.5204, 73.8567, "Shivajinagar"),
        (18.5642, 73.7769, "Hinjewadi IT Park"),
        (18.4655, 73.8714, "Katraj Bypass"),
        (18.5089, 73.9260, "Nagar Road"),
        (18.5793, 73.9120, "Viman Nagar"),
    ],
    "Ahmedabad": [
        (23.0225, 72.5714, "CG Road"),
        (23.0395, 72.5520, "Sardar Patel Ring Road"),
        (23.0732, 72.5210, "SG Highway"),
        (22.9800, 72.5800, "NH-48"),
        (23.0100, 72.6000, "Narol-Isanpur Road"),
    ],

    # ── STATE CAPITALS ─────────────────────────────────────────
    "Lucknow": [
        (26.8467, 80.9462, "Hazratganj"),
        (26.8800, 80.9200, "Amausi Airport Road"),
        (26.8200, 81.0000, "Faizabad Road"),
        (26.8550, 80.9720, "Gomti Nagar"),
        (26.7800, 80.8800, "Kanpur Road"),
    ],
    "Jaipur": [
        (26.9124, 75.7873, "MI Road"),
        (26.8900, 75.8000, "Tonk Road"),
        (26.9400, 75.8200, "Ajmer Road"),
        (26.8500, 75.7600, "Sanganer Airport Road"),
        (26.9200, 75.7400, "Sikar Road"),
    ],
    "Bhopal": [
        (23.2599, 77.4126, "New Market"),
        (23.2800, 77.4500, "Hoshangabad Road"),
        (23.2400, 77.4800, "Kolar Road"),
        (23.2900, 77.3900, "Berasia Road"),
        (23.2100, 77.4300, "Raisen Road"),
    ],
    "Patna": [
        (25.5941, 85.1376, "Gandhi Maidan"),
        (25.6100, 85.0800, "Bailey Road"),
        (25.5700, 85.1800, "Ashok Rajpath"),
        (25.6200, 85.1400, "NH-30"),
        (25.5800, 85.0600, "Danapur Road"),
    ],
    "Raipur": [
        (21.2514, 81.6296, "Shankar Nagar"),
        (21.2700, 81.6500, "GE Road"),
        (21.2200, 81.6100, "Ring Road 1"),
        (21.2900, 81.6000, "Durg Highway"),
        (21.2400, 81.6800, "Airport Road"),
    ],
    "Ranchi": [
        (23.3441, 85.3096, "Main Road"),
        (23.3600, 85.3300, "Kanke Road"),
        (23.3200, 85.2800, "NH-33"),
        (23.3800, 85.3000, "Namkum Road"),
        (23.3000, 85.3500, "Ratu Road"),
    ],
    "Bhubaneswar": [
        (20.2961, 85.8245, "Raj Mahal Square"),
        (20.3100, 85.8100, "NH-16"),
        (20.2700, 85.8400, "Janpath"),
        (20.3300, 85.8500, "Nandankanan Road"),
        (20.2500, 85.8000, "Airport Road"),
    ],
    "Guwahati": [
        (26.1445, 91.7362, "Paltan Bazaar"),
        (26.1600, 91.7600, "NH-37"),
        (26.1200, 91.7100, "GS Road"),
        (26.1700, 91.7000, "Maligaon"),
        (26.1300, 91.7800, "Khanapara"),
    ],
    "Thiruvananthapuram": [
        (8.5241,  76.9366, "Statue Junction"),
        (8.5400,  76.9500, "NH-66"),
        (8.5000,  76.9200, "Karamana Junction"),
        (8.5600,  76.9700, "Kesavadasapuram"),
        (8.4800,  76.9100, "Technopark Road"),
    ],
    "Panaji": [
        (15.4909, 73.8278, "Panjim City Centre"),
        (15.5000, 73.8400, "NH-66 Goa"),
        (15.4700, 73.8100, "Mandovi Bridge"),
        (15.5100, 73.8600, "Porvorim"),
        (15.4600, 73.8300, "Miramar"),
    ],
    "Shimla": [
        (31.1048, 77.1734, "The Ridge"),
        (31.0900, 77.1600, "Cart Road"),
        (31.1200, 77.1900, "Bypass Road"),
        (31.0700, 77.1500, "Tara Devi Road"),
        (31.1300, 77.2000, "Sanjauli"),
    ],
    "Dehradun": [
        (30.3165, 78.0322, "Clock Tower"),
        (30.3300, 78.0500, "Haridwar Road"),
        (30.3000, 78.0100, "Saharanpur Road"),
        (30.3500, 78.0700, "Rajpur Road"),
        (30.2900, 78.0400, "Raipur Road"),
    ],
    "Chandigarh": [
        (30.7333, 76.7794, "Sector 17"),
        (30.7500, 76.8000, "NH-5"),
        (30.7100, 76.7600, "Industrial Area"),
        (30.7600, 76.7400, "Panchkula Road"),
        (30.7200, 76.8200, "Airport Road"),
    ],
    "Imphal": [
        (24.8170, 93.9368, "Khwairamband Bazaar"),
        (24.8300, 93.9500, "NH-102"),
        (24.8000, 93.9200, "Singjamei"),
        (24.8500, 93.9100, "Porompat"),
        (24.7900, 93.9600, "Airport Road Imphal"),
    ],
    "Shillong": [
        (25.5788, 91.8933, "Police Bazaar"),
        (25.5900, 91.9100, "Jail Road"),
        (25.5600, 91.8700, "Laitumkhrah"),
        (25.6000, 91.8600, "Nongthymmai"),
        (25.5500, 91.9000, "Mawlai"),
    ],
    "Aizawl": [
        (23.7271, 92.7176, "Bara Bazaar"),
        (23.7400, 92.7300, "Chanmari"),
        (23.7100, 92.7000, "Zemabawk"),
        (23.7500, 92.7400, "Bungkawn"),
        (23.7200, 92.7500, "Dinthar"),
    ],
    "Kohima": [
        (25.6751, 94.1086, "Kohima Town"),
        (25.6900, 94.1200, "NH-29"),
        (25.6600, 94.0900, "Dimapur Road"),
        (25.7000, 94.1000, "Purana Bazaar"),
        (25.6500, 94.1300, "Jail Colony Road"),
    ],
    "Itanagar": [
        (27.0844, 93.6053, "Itanagar Town"),
        (27.0900, 93.6200, "NH-415"),
        (27.0700, 93.5900, "Naharlagun"),
        (27.1000, 93.6400, "Banderdewa"),
        (27.0600, 93.6100, "Nirjuli"),
    ],
    "Agartala": [
        (23.8315, 91.2868, "Battala"),
        (23.8500, 91.3000, "NH-44"),
        (23.8100, 91.2700, "Airport Road Agartala"),
        (23.8600, 91.2600, "Indranagar"),
        (23.8200, 91.3100, "Ramnagar"),
    ],
    "Gangtok": [
        (27.3389, 88.6065, "MG Marg"),
        (27.3500, 88.6200, "NH-10"),
        (27.3200, 88.5900, "Tadong"),
        (27.3600, 88.6300, "Deorali"),
        (27.3100, 88.6100, "Ranipool"),
    ],
    "Dispur": [
        (26.1433, 91.7898, "Dispur Last Gate"),
        (26.1500, 91.8000, "VIP Road Dispur"),
        (26.1300, 91.7700, "Lokhra"),
        (26.1600, 91.8100, "Beltola"),
        (26.1200, 91.8200, "Hatigaon"),
    ],

    # ── UNION TERRITORIES ──────────────────────────────────────
    "Port Blair": [
        (11.6234, 92.7265, "Aberdeen Bazaar"),
        (11.6300, 92.7400, "NH-223"),
        (11.6100, 92.7100, "Phoenix Bay"),
        (11.6400, 92.7500, "Delanipur"),
        (11.6000, 92.7300, "Haddo"),
    ],
    "Silvassa": [
        (20.2740, 73.0169, "Silvassa Town"),
        (20.2800, 73.0300, "NH-48 Silvassa"),
        (20.2600, 72.9900, "Amli"),
        (20.2900, 73.0000, "Khanvel Road"),
        (20.2500, 73.0200, "Vasona"),
    ],
    "Daman": [
        (20.3974, 72.8328, "Daman Town"),
        (20.4100, 72.8400, "NH-48 Daman"),
        (20.3800, 72.8200, "Nani Daman"),
        (20.4200, 72.8500, "Moti Daman"),
        (20.3700, 72.8100, "Devka"),
    ],
    "Kavaratti": [
        (10.5669, 72.6420, "Kavaratti Main Road"),
        (10.5700, 72.6500, "Kavaratti Beach Road"),
        (10.5600, 72.6300, "Kavaratti Harbour"),
        (10.5800, 72.6400, "Kavaratti North"),
        (10.5500, 72.6600, "Kavaratti South"),
    ],
    "Puducherry": [
        (11.9416, 79.8083, "MG Road Puducherry"),
        (11.9500, 79.8200, "NH-45A"),
        (11.9200, 79.7900, "Romain Rolland Street"),
        (11.9600, 79.8300, "Villianur Road"),
        (11.9100, 79.8100, "Lawspet"),
    ],
    "Leh": [
        (34.1526, 77.5771, "Leh Main Bazaar"),
        (34.1600, 77.5900, "Srinagar-Leh Highway"),
        (34.1400, 77.5600, "Choglamsar"),
        (34.1700, 77.5500, "Phyang Road"),
        (34.1300, 77.5800, "Spituk"),
    ],
    "Srinagar": [
        (34.0837, 74.7973, "Lal Chowk"),
        (34.1000, 74.8100, "NH-44 Srinagar"),
        (34.0700, 74.7800, "Residency Road"),
        (34.1100, 74.7600, "Bypass Road Srinagar"),
        (34.0600, 74.8200, "Jawahar Nagar"),
    ],
    # ── ANDHRA PRADESH ─────────────────────────────────────────
    "Visakhapatnam": [
        (17.6868, 83.2185, "RK Beach Road"),
        (17.7200, 83.2000, "NH-16 Vizag"),
        (17.6600, 83.2400, "Gajuwaka"),
        (17.7400, 83.2200, "Rushikonda"),
        (17.6900, 83.1800, "MVP Colony"),
    ],
    "Vijayawada": [
        (16.5062, 80.6480, "Benz Circle"),
        (16.5200, 80.6200, "NH-65"),
        (16.4900, 80.6700, "Gollapudi"),
        (16.5400, 80.6100, "Bandar Road"),
        (16.5000, 80.6900, "Auto Nagar"),
    ],
    "Tirupati": [
        (13.6288, 79.4192, "Alipiri Road"),
        (13.6400, 79.4300, "NH-716"),
        (13.6100, 79.4000, "Renigunta Road"),
        (13.6500, 79.4500, "Tiruchanur Road"),
        (13.6200, 79.3900, "Karakambadi Road"),
    ],

    # ── TELANGANA ──────────────────────────────────────────────
    "Warangal": [
        (17.9784, 79.5941, "Hanamkonda"),
        (17.9900, 79.6100, "NH-163"),
        (17.9600, 79.5700, "Kazipet Road"),
        (18.0000, 79.5500, "Narsampet Road"),
        (17.9500, 79.6200, "Desaipet Road"),
    ],

    # ── TAMIL NADU ─────────────────────────────────────────────
    "Coimbatore": [
        (11.0168, 76.9558, "Gandhipuram"),
        (11.0300, 76.9700, "Avinashi Road"),
        (11.0000, 76.9400, "Ukkadam"),
        (11.0500, 76.9900, "Peelamedu"),
        (10.9900, 76.9600, "Singanallur"),
    ],
    "Madurai": [
        (9.9252,  78.1198, "Meenakshi Amman Temple Road"),
        (9.9400,  78.1300, "NH-38"),
        (9.9100,  78.1000, "Mattuthavani"),
        (9.9500,  78.1500, "Bypass Road Madurai"),
        (9.9000,  78.1200, "Thirunagar"),
    ],
    "Salem": [
        (11.6643, 78.1460, "Four Roads"),
        (11.6800, 78.1600, "NH-44 Salem"),
        (11.6500, 78.1300, "Hasthampatti"),
        (11.6900, 78.1200, "Gugai"),
        (11.6400, 78.1600, "Shevapet"),
    ],
    "Tiruchirappalli": [
        (10.7905, 78.7047, "Chathiram Bus Stand"),
        (10.8000, 78.7200, "NH-45"),
        (10.7800, 78.6900, "Srirangam"),
        (10.8100, 78.7300, "Thillai Nagar"),
        (10.7700, 78.7100, "Woraiyur"),
    ],

    # ── KARNATAKA ──────────────────────────────────────────────
    "Mysuru": [
        (12.2958, 76.6394, "Mysore Palace Road"),
        (12.3100, 76.6500, "NH-275"),
        (12.2800, 76.6200, "Bannimantap"),
        (12.3200, 76.6600, "Hunsur Road"),
        (12.2700, 76.6400, "Ring Road Mysuru"),
    ],
    "Mangaluru": [
        (12.9141, 74.8560, "Hampankatta"),
        (12.9200, 74.8700, "NH-66 Mangalore"),
        (12.9000, 74.8400, "Bunts Hostel Road"),
        (12.9300, 74.8800, "Surathkal Road"),
        (12.8900, 74.8600, "Kankanady"),
    ],
    "Hubballi": [
        (15.3647, 75.1240, "Gokul Road"),
        (15.3800, 75.1400, "NH-48 Hubli"),
        (15.3500, 75.1100, "Vidyanagar"),
        (15.3900, 75.1500, "Unkal"),
        (15.3400, 75.1300, "Keshwapur"),
    ],

    # ── MAHARASHTRA ────────────────────────────────────────────
    "Nagpur": [
        (21.1458, 79.0882, "Sitabuldi"),
        (21.1600, 79.1000, "NH-44 Nagpur"),
        (21.1300, 79.0700, "Wardha Road"),
        (21.1700, 79.0600, "Amravati Road"),
        (21.1200, 79.1100, "Hingna Road"),
    ],
    "Nashik": [
        (19.9975, 73.7898, "CBS Chowk"),
        (20.0100, 73.8000, "NH-60"),
        (19.9800, 73.7700, "Gangapur Road"),
        (20.0200, 73.8200, "Dwarka Circle"),
        (19.9700, 73.8100, "Satpur"),
    ],
    "Aurangabad": [
        (19.8762, 75.3433, "Kranti Chowk"),
        (19.8900, 75.3600, "NH-52"),
        (19.8600, 75.3200, "Jalna Road"),
        (19.9000, 75.3100, "Garkheda"),
        (19.8500, 75.3500, "Cidco"),
    ],
    "Solapur": [
        (17.6599, 75.9064, "Hotgi Road"),
        (17.6700, 75.9200, "NH-52 Solapur"),
        (17.6500, 75.8900, "Akkalkot Road"),
        (17.6800, 75.9300, "Pune Road Solapur"),
        (17.6400, 75.9100, "Vijapur Road"),
    ],

    # ── GUJARAT ────────────────────────────────────────────────
    "Surat": [
        (21.1702, 72.8311, "Ring Road Surat"),
        (21.1800, 72.8400, "NH-48 Surat"),
        (21.1600, 72.8200, "Adajan"),
        (21.1900, 72.8500, "Sachin Road"),
        (21.1500, 72.8300, "Udhna"),
    ],
    "Vadodara": [
        (22.3072, 73.1812, "Alkapuri"),
        (22.3200, 73.1900, "NH-48 Vadodara"),
        (22.2900, 73.1700, "Fatehgunj"),
        (22.3300, 73.2000, "Manjalpur"),
        (22.2800, 73.1900, "Sayajigunj"),
    ],
    "Rajkot": [
        (22.3039, 70.8022, "Kalawad Road"),
        (22.3200, 70.8100, "NH-27 Rajkot"),
        (22.2900, 70.7900, "Gondal Road"),
        (22.3300, 70.8200, "Aji Road"),
        (22.2800, 70.8100, "150 Ft Ring Road"),
    ],

    # ── RAJASTHAN ──────────────────────────────────────────────
    "Jodhpur": [
        (26.2389, 73.0243, "Sojati Gate"),
        (26.2500, 73.0400, "NH-62"),
        (26.2200, 73.0100, "Chopasni Road"),
        (26.2600, 73.0500, "Paota"),
        (26.2100, 73.0300, "Residency Road Jodhpur"),
    ],
    "Udaipur": [
        (24.5854, 73.7125, "Chetak Circle"),
        (24.6000, 73.7200, "NH-48 Udaipur"),
        (24.5700, 73.7000, "Hiran Magri"),
        (24.6100, 73.7300, "Bedla Road"),
        (24.5600, 73.7200, "Pratap Nagar Udaipur"),
    ],
    "Kota": [
        (25.2138, 75.8648, "Gumanpura"),
        (25.2300, 75.8800, "NH-27 Kota"),
        (25.2000, 75.8500, "Vigyan Nagar"),
        (25.2400, 75.8600, "Talwandi"),
        (25.1900, 75.8700, "Rangpur Road"),
    ],

    # ── UTTAR PRADESH ──────────────────────────────────────────
    "Kanpur": [
        (26.4499, 80.3319, "Naveen Market"),
        (26.4600, 80.3500, "GT Road Kanpur"),
        (26.4400, 80.3100, "Kalyanpur"),
        (26.4700, 80.3600, "Fazalganj"),
        (26.4300, 80.3400, "Rawatpur"),
    ],
    "Agra": [
        (27.1767, 78.0081, "Taj Mahal Road"),
        (27.1900, 78.0200, "NH-19 Agra"),
        (27.1600, 77.9900, "Sikandra Road"),
        (27.2000, 78.0300, "Yamuna Expressway"),
        (27.1500, 78.0100, "Fatehabad Road"),
    ],
    "Varanasi": [
        (25.3176, 82.9739, "Godaulia"),
        (25.3300, 82.9900, "NH-19 Varanasi"),
        (25.3000, 82.9600, "Lanka"),
        (25.3400, 83.0000, "Sarnath Road"),
        (25.2900, 82.9800, "BHU Road"),
    ],
    "Prayagraj": [
        (25.4358, 81.8463, "Civil Lines"),
        (25.4500, 81.8600, "NH-19 Prayagraj"),
        (25.4200, 81.8300, "Naini Bridge"),
        (25.4600, 81.8700, "Phaphamau"),
        (25.4100, 81.8500, "Jhunsi"),
    ],
    "Meerut": [
        (28.9845, 77.7064, "Hapur Road"),
        (29.0000, 77.7200, "NH-58"),
        (28.9700, 77.6900, "Delhi Road Meerut"),
        (29.0100, 77.7300, "Roorkee Road"),
        (28.9600, 77.7100, "Modipuram"),
    ],

    # ── WEST BENGAL ────────────────────────────────────────────
    "Asansol": [
        (23.6889, 86.9661, "GT Road Asansol"),
        (23.7000, 86.9800, "NH-19 Asansol"),
        (23.6800, 86.9500, "Burnpur Road"),
        (23.7100, 86.9900, "Raniganj Road"),
        (23.6700, 86.9700, "Kulti"),
    ],
    "Siliguri": [
        (26.7271, 88.3953, "Sevoke Road"),
        (26.7400, 88.4100, "NH-10 Siliguri"),
        (26.7100, 88.3800, "Bagdogra Road"),
        (26.7500, 88.4200, "Hill Cart Road"),
        (26.7000, 88.4000, "Matigara"),
    ],

    # ── MADHYA PRADESH ─────────────────────────────────────────
    "Indore": [
        (22.7196, 75.8577, "Vijay Nagar"),
        (22.7300, 75.8700, "AB Road Indore"),
        (22.7100, 75.8400, "Palasia"),
        (22.7400, 75.8800, "Bypass Road Indore"),
        (22.7000, 75.8600, "Rajwada"),
    ],
    "Jabalpur": [
        (23.1815, 79.9864, "Napier Town"),
        (23.1900, 80.0000, "NH-30 Jabalpur"),
        (23.1700, 79.9700, "Adhartal"),
        (23.2000, 80.0100, "Damoh Road"),
        (23.1600, 79.9900, "Gorakhpur Road Jabalpur"),
    ],
    "Gwalior": [
        (26.2183, 78.1828, "City Centre Gwalior"),
        (26.2300, 78.2000, "NH-44 Gwalior"),
        (26.2100, 78.1700, "Lashkar"),
        (26.2400, 78.2100, "Morar"),
        (26.2000, 78.1900, "Thatipur"),
    ],

    # ── PUNJAB & HARYANA ───────────────────────────────────────
    "Ludhiana": [
        (30.9010, 75.8573, "Ferozepur Road"),
        (30.9100, 75.8700, "NH-44 Ludhiana"),
        (30.8900, 75.8400, "GT Road Ludhiana"),
        (30.9200, 75.8800, "Pakhowal Road"),
        (30.8800, 75.8600, "Gill Road"),
    ],
    "Amritsar": [
        (31.6340, 74.8723, "Golden Temple Road"),
        (31.6500, 74.8900, "GT Road Amritsar"),
        (31.6200, 74.8600, "Ranjit Avenue"),
        (31.6600, 74.9000, "Majitha Road"),
        (31.6100, 74.8800, "Lawrence Road"),
    ],
    "Faridabad": [
        (28.4089, 77.3178, "NIT Faridabad"),
        (28.4200, 77.3300, "NH-19 Faridabad"),
        (28.3900, 77.3000, "Mathura Road"),
        (28.4300, 77.3400, "Old Faridabad"),
        (28.3800, 77.3200, "Ballabhgarh"),
    ],
    "Gurugram": [
        (28.4595, 77.0266, "Cyber City"),
        (28.4700, 77.0400, "NH-48 Gurugram"),
        (28.4400, 77.0100, "Golf Course Road"),
        (28.4800, 77.0500, "Sohna Road"),
        (28.4300, 77.0300, "MG Road Gurugram"),
    ],

    # ── BIHAR & JHARKHAND ──────────────────────────────────────
    "Gaya": [
        (24.7955, 85.0002, "Bodh Gaya Road"),
        (24.8100, 85.0200, "NH-83"),
        (24.7800, 84.9800, "Station Road Gaya"),
        (24.8200, 85.0300, "Delha Road"),
        (24.7700, 85.0100, "Akhouri Bigha"),
    ],
    "Dhanbad": [
        (23.7957, 86.4304, "Bank More"),
        (23.8100, 86.4500, "NH-18 Dhanbad"),
        (23.7800, 86.4100, "Jharia Road"),
        (23.8200, 86.4600, "Katras Road"),
        (23.7700, 86.4300, "Sindri Road"),
    ],

    # ── ODISHA ─────────────────────────────────────────────────
    "Cuttack": [
        (20.4625, 85.8828, "Badambadi"),
        (20.4700, 85.9000, "NH-16 Cuttack"),
        (20.4500, 85.8700, "Mangalabag"),
        (20.4800, 85.9100, "Buxi Bazaar"),
        (20.4400, 85.8900, "Tulsipur"),
    ],
    "Rourkela": [
        (22.2604, 84.8536, "Udit Nagar"),
        (22.2700, 84.8700, "NH-143"),
        (22.2500, 84.8400, "Birsa Munda Road"),
        (22.2800, 84.8800, "Chhend Colony"),
        (22.2400, 84.8600, "Panposh Road"),
    ],

    # ── KERALA ─────────────────────────────────────────────────
    "Kochi": [
        (9.9312,  76.2673, "MG Road Kochi"),
        (9.9400,  76.2800, "NH-66 Kochi"),
        (9.9200,  76.2500, "Edapally Junction"),
        (9.9500,  76.2900, "Kakkanad IT Park"),
        (9.9100,  76.2700, "Vytilla Hub"),
    ],
    "Kozhikode": [
        (11.2588, 75.7804, "Calicut Beach Road"),
        (11.2700, 75.7900, "NH-66 Kozhikode"),
        (11.2500, 75.7700, "Palayam"),
        (11.2800, 75.8000, "Mavoor Road"),
        (11.2400, 75.7900, "Kalapuram"),
    ],
    "Thrissur": [
        (10.5276, 76.2144, "Round South"),
        (10.5400, 76.2300, "NH-544"),
        (10.5100, 76.2000, "Poothole Road"),
        (10.5500, 76.2400, "Ayyanthole"),
        (10.5000, 76.2200, "Thrissur Bypass"),
    ],
}


def safe_get(url, params, retries=3, backoff=2):
    """Robust GET with retries and error detection."""
    for attempt in range(retries):
        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                # Detect TomTom error responses
                if "detailedError" in data or "errorText" in data:
                    return None
                return data
            elif response.status_code == 429:
                time.sleep(backoff * (attempt + 1))
            else:
                return None
        except requests.exceptions.Timeout:
            time.sleep(backoff)
        except Exception:
            return None
    return None

def get_traffic_flow(lat, lon):
    """Fetch flow data for a single coordinate."""
    url = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"
    params = {
        "key": API_KEY,
        "point": f"{lat},{lon}",
        "unit": "KMPH",
        "thickness": 2,
        "openLr": False
    }
    return safe_get(url, params)

def get_city_traffic(city_name):
    """
    Fetch flow data for all key segments in a city.
    Returns list of dicts with segment-level stats.
    """
    segments = CITY_SEGMENTS.get(city_name, [])
    results = []

    for lat, lon, label in segments:
        data = get_traffic_flow(lat, lon)
        if data and "flowSegmentData" in data:
            flow = data["flowSegmentData"]
            current_speed = flow.get("currentSpeed")
            free_flow_speed = flow.get("freeFlowSpeed")
            confidence = flow.get("confidence")       # 0.0 to 1.0
            road_closure = flow.get("roadClosure", False)

            # Skip clearly invalid entries
            if current_speed is None or free_flow_speed is None or free_flow_speed == 0:
                continue
            if not (0 < current_speed <= 200) or not (0 < free_flow_speed <= 200):
                continue

            congestion_ratio = current_speed / free_flow_speed
            congestion_pct = round((1 - congestion_ratio) * 100, 2)

            results.append({
                "label": label,
                "lat": lat,
                "lon": lon,
                "current_speed": current_speed,
                "free_flow_speed": free_flow_speed,
                "confidence": round(confidence, 2) if confidence else 0.5,
                "road_closure": road_closure,
                "congestion_pct": congestion_pct,
                "congestion_ratio": round(congestion_ratio, 3),
            })
        time.sleep(0.2)  # gentle rate limiting

    return results

def get_traffic_incidents(lat, lon, radius_deg=0.3):
    """
    Fetch incidents using corrected TomTom v5 API format.
    radius_deg ~0.3 ≈ 33km bounding box — better city coverage.
    """
    url = "https://api.tomtom.com/traffic/services/5/incidentDetails"
    params = {
        "key": API_KEY,
        "bbox": f"{lon - radius_deg},{lat - radius_deg},{lon + radius_deg},{lat + radius_deg}",
        "fields": "{incidents{type,geometry{coordinates},properties{iconCategory,magnitudeOfDelay,events{description,code,iconCategory}}}}",
        "language": "en-GB",
        "timeValidityFilter": "present"
    }
    return safe_get(url, params)

def get_city_incidents(city_name):
    """
    Returns parsed incident list for a city with category + severity.
    """
    coords = CITY_SEGMENTS[city_name][0]  # use city center
    lat, lon = coords[0], coords[1]
    raw = get_traffic_incidents(lat, lon)

    incidents = []
    if raw and "incidents" in raw:
        for inc in raw["incidents"]:
            props = inc.get("properties", {})
            geo = inc.get("geometry", {}).get("coordinates", [])
            events = props.get("events", [{}])
            description = events[0].get("description", "Unknown") if events else "Unknown"
            incidents.append({
                "type": inc.get("type", "Unknown"),
                "category": props.get("iconCategory", "Unknown"),
                "delay": props.get("magnitudeOfDelay", 0),
                "description": description,
                "coordinates": geo,
            })

    return incidents

def get_simulated_signal_data(city_name):
    """
    Simulates traffic signal states for key junctions in each city.
    In production, replace with real signal API (e.g., city ATMS feeds).
    Returns list of signal dicts.
    """
    import random
    import math
    from datetime import datetime

    segments = CITY_SEGMENTS.get(city_name, [])
    signals = []
    hour = datetime.now().hour

    # Peak hours: morning 8-10, evening 17-20
    is_peak = (8 <= hour <= 10) or (17 <= hour <= 20)

    for lat, lon, label in segments:
        # Simulate green duration based on time of day
        base_green = 45 if is_peak else 30
        noise = random.randint(-5, 5)
        green_duration = base_green + noise

        red_duration = 90 - green_duration
        cycle_position = (datetime.now().second + hash(label) % 60) % 90

        if cycle_position < green_duration:
            state = "GREEN"
        elif cycle_position < green_duration + 5:
            state = "YELLOW"
        else:
            state = "RED"

        queue_length = int(
            (red_duration / 90) * 40 * (1.5 if is_peak else 1.0)
            + random.uniform(-3, 3)
        )

        signals.append({
            "junction": label,
            "lat": lat,
            "lon": lon,
            "state": state,
            "green_duration": green_duration,
            "red_duration": red_duration,
            "queue_length": max(0, queue_length),
            "is_peak": is_peak,
        })

    return signals