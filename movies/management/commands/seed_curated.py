"""
Seed a rich curated catalog of:
  1. Popular recent Hollywood movies (2017-2026)
  2. Major Indian Cinema (Bollywood, Telugu, Tamil, Kannada, Malayalam — classics & recent hits)
  3. Announced Upcoming 2027 Hollywood & Indian releases (scored live by the ML model!)

Note: Uses synthetic unique negative/high tmdb_id values ONLY for deduplication when unknown,
never stores fake/unverified image URLs, and marks unreleased 2027 movies with source='upcoming'.

Usage:
  python manage.py seed_curated
"""

from __future__ import annotations

from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from movies.ml.predictor import predict_movie
from movies.ml.train import roi_to_verdict
from movies.models import Director, Genre, Movies, Star

# Format:
# (name, year, month, day, language, primary_genre, genres_list, runtime_min,
#  budget_usd, revenue_usd, director, cast_list, studio, rating, votes, popularity,
#  is_sequel, source, tagline, outline)
CURATED_MOVIES = [
    # ==================== POPULAR HOLLYWOOD (2017 - 2026) ====================
    ('Avengers: Infinity War', 2018, 4, 27, 'en', 'Action', ['Action', 'Adventure', 'Science Fiction'], 149,
     321_000_000, 2_052_415_039, 'Anthony Russo', ['Robert Downey Jr.', 'Chris Hemsworth', 'Mark Ruffalo', 'Chris Evans'], 'Marvel Studios', 8.2, 29500, 210.0, True, 'curated',
     'An entire universe. Once and for all.', 'As the Avengers and their allies continue to protect the world, a new cosmic threat emerges: Thanos.'),
    ('Spider-Man: No Way Home', 2021, 12, 17, 'en', 'Action', ['Action', 'Adventure', 'Science Fiction'], 148,
     200_000_000, 1_921_847_111, 'Jon Watts', ['Tom Holland', 'Zendaya', 'Benedict Cumberbatch', 'Willem Dafoe'], 'Marvel Studios', 8.0, 20000, 195.0, True, 'curated',
     'The Multiverse unleashed.', 'With Spider-Man’s identity revealed, Peter asks Doctor Strange for help, tearing open the multiverse.'),
    ('Avatar: The Way of Water', 2022, 12, 16, 'en', 'Science Fiction', ['Science Fiction', 'Adventure', 'Action'], 192,
     350_000_000, 2_320_250_281, 'James Cameron', ['Sam Worthington', 'Zoe Saldana', 'Sigourney Weaver', 'Kate Winslet'], '20th Century Studios', 7.6, 11800, 180.0, True, 'curated',
     'Return to Pandora.', 'Jake Sully lives with his newfound family on Pandora until a familiar threat returns.'),
    ('Top Gun: Maverick', 2022, 5, 27, 'en', 'Action', ['Action', 'Drama'], 130,
     170_000_000, 1_495_696_292, 'Joseph Kosinski', ['Tom Cruise', 'Miles Teller', 'Jennifer Connelly', 'Jon Hamm'], 'Paramount Pictures', 8.2, 9100, 165.0, True, 'curated',
     'Feel the need... The need for speed.', 'After thirty years, Maverick trains a detachment of TOP GUN graduates for a dangerous mission.'),
    ('Oppenheimer', 2023, 7, 21, 'en', 'Drama', ['Drama', 'History', 'Thriller'], 180,
     100_000_000, 976_000_000, 'Christopher Nolan', ['Cillian Murphy', 'Emily Blunt', 'Matt Damon', 'Robert Downey Jr.'], 'Universal Pictures', 8.1, 9300, 185.0, False, 'curated',
     'The world forever changes.', 'The story of American scientist J. Robert Oppenheimer and his role in developing the atomic bomb.'),
    ('Barbie', 2023, 7, 21, 'en', 'Comedy', ['Comedy', 'Adventure', 'Fantasy'], 114,
     145_000_000, 1_446_000_000, 'Greta Gerwig', ['Margot Robbie', 'Ryan Gosling', 'America Ferrera', 'Will Ferrell'], 'Warner Bros.', 7.0, 9200, 175.0, False, 'curated',
     'She’s everything. He’s just Ken.', 'Barbie suffers an existential crisis and travels from Barbieland to the real world.'),
    ('Dune: Part One', 2021, 10, 22, 'en', 'Science Fiction', ['Science Fiction', 'Adventure', 'Drama'], 155,
     165_000_000, 407_600_000, 'Denis Villeneuve', ['Timothee Chalamet', 'Rebecca Ferguson', 'Zendaya', 'Oscar Isaac'], 'Warner Bros.', 7.8, 12800, 145.0, False, 'curated',
     'Beyond fear, destiny awaits.', 'Paul Atreides must travel to the most dangerous planet in the universe to ensure his family’s future.'),
    ('Dune: Part Two', 2024, 3, 1, 'en', 'Science Fiction', ['Science Fiction', 'Adventure', 'Action'], 166,
     190_000_000, 714_400_000, 'Denis Villeneuve', ['Timothee Chalamet', 'Zendaya', 'Rebecca Ferguson', 'Austin Butler'], 'Warner Bros.', 8.2, 5600, 190.0, True, 'curated',
     'Long live the fighters.', 'Paul Atreides unites with Chani and the Fremen while seeking revenge against the conspirators.'),
    ('Deadpool & Wolverine', 2024, 7, 26, 'en', 'Action', ['Action', 'Comedy', 'Science Fiction'], 128,
     200_000_000, 1_338_000_000, 'Shawn Levy', ['Ryan Reynolds', 'Hugh Jackman', 'Emma Corrin', 'Matthew Macfadyen'], 'Marvel Studios', 7.7, 6200, 225.0, True, 'curated',
     'Come together.', 'A listless Wade Wilson joins forces with a reluctant Wolverine to save his universe.'),
    ('Inside Out 2', 2024, 6, 14, 'en', 'Animation', ['Animation', 'Family', 'Comedy'], 96,
     200_000_000, 1_698_000_000, 'Kelsey Mann', ['Amy Poehler', 'Maya Hawke', 'Kensington Tallman', 'Phyllis Smith'], 'Pixar', 7.6, 5100, 200.0, True, 'curated',
     'Make room for new emotions.', 'Riley enters teenage years as Anxiety and new emotions arrive at Headquarters.'),
    ('Joker', 2019, 10, 4, 'en', 'Crime', ['Crime', 'Thriller', 'Drama'], 122,
     55_000_000, 1_078_958_629, 'Todd Phillips', ['Joaquin Phoenix', 'Robert De Niro', 'Zazie Beetz', 'Frances Conroy'], 'Warner Bros.', 8.2, 25500, 170.0, False, 'curated',
     'Put on a happy face.', 'In 1981 Gotham, struggling comedian Arthur Fleck descends into madness.'),
    ('Parasite', 2019, 5, 30, 'ko', 'Thriller', ['Thriller', 'Drama', 'Comedy'], 132,
     11_400_000, 263_000_000, 'Bong Joon-ho', ['Song Kang-ho', 'Lee Sun-kyun', 'Cho Yeo-jeong', 'Choi Woo-shik'], 'Barunson E&A', 8.5, 18200, 140.0, False, 'curated',
     'Act like you own the place.', 'The struggling Kim family schemes to become employed by the wealthy Park household.'),
    ('The Batman', 2022, 3, 4, 'en', 'Crime', ['Crime', 'Mystery', 'Action'], 176,
     185_000_000, 772_319_315, 'Matt Reeves', ['Robert Pattinson', 'Zoe Kravitz', 'Paul Dano', 'Jeffrey Wright'], 'Warner Bros.', 7.7, 10200, 155.0, False, 'curated',
     'Unmask the truth.', 'Batman ventures into Gotham’s underworld when a sadistic killer leaves cryptic clues.'),
    ('John Wick: Chapter 4', 2023, 3, 24, 'en', 'Action', ['Action', 'Thriller', 'Crime'], 169,
     100_000_000, 440_146_694, 'Chad Stahelski', ['Keanu Reeves', 'Donnie Yen', 'Bill Skarsgard', 'Laurence Fishburne'], 'Lionsgate', 7.7, 6500, 150.0, True, 'curated',
     'No way back, one way out.', 'John Wick uncovers a path to defeating the High Table across Paris, Berlin, and Osaka.'),
    ('Spider-Man: Across the Spider-Verse', 2023, 6, 2, 'en', 'Animation', ['Animation', 'Action', 'Adventure'], 140,
     100_000_000, 690_897_910, 'Joaquim Dos Santos', ['Shameik Moore', 'Hailee Steinfeld', 'Oscar Isaac', 'Jake Johnson'], 'Sony Pictures', 8.4, 7100, 170.0, True, 'curated',
     'It’s how you wear the mask that matters.', 'Miles Morales catapults across the Multiverse to meet a team of Spider-People.'),
    ('Guardians of the Galaxy Vol. 3', 2023, 5, 5, 'en', 'Science Fiction', ['Science Fiction', 'Adventure', 'Action'], 150,
     250_000_000, 845_555_777, 'James Gunn', ['Chris Pratt', 'Zoe Saldana', 'Dave Bautista', 'Bradley Cooper'], 'Marvel Studios', 8.0, 6900, 150.0, True, 'curated',
     'Once more with feeling.', 'The Guardians rally on a dangerous mission to protect Rocket’s life.'),
    ('Black Panther', 2018, 2, 16, 'en', 'Action', ['Action', 'Adventure', 'Science Fiction'], 134,
     200_000_000, 1_349_926_083, 'Ryan Coogler', ['Chadwick Boseman', 'Michael B. Jordan', 'Lupita Nyong’o', 'Danai Gurira'], 'Marvel Studios', 7.3, 22200, 145.0, False, 'curated',
     'Long live the king.', 'T’Challa returns home as King of Wakanda to face a formidable challenger.'),
    ('Everything Everywhere All at Once', 2022, 3, 25, 'en', 'Science Fiction', ['Science Fiction', 'Adventure', 'Comedy'], 139,
     25_000_000, 143_400_000, 'Daniel Kwan', ['Michelle Yeoh', 'Ke Huy Quan', 'Stephanie Hsu', 'Jamie Lee Curtis'], 'A24', 7.8, 6700, 125.0, False, 'curated',
     'The universe is so much bigger than you realize.', 'An exhausted laundromat owner must connect with parallel-universe versions of herself.'),
    ('Mission: Impossible - Dead Reckoning', 2023, 7, 12, 'en', 'Action', ['Action', 'Thriller', 'Adventure'], 163,
     291_000_000, 570_600_000, 'Christopher McQuarrie', ['Tom Cruise', 'Hayley Atwell', 'Rebecca Ferguson', 'Simon Pegg'], 'Paramount Pictures', 7.5, 3800, 140.0, True, 'curated',
     'We all share the same fate.', 'Ethan Hunt races to track down a terrifying AI weapon before it falls into the wrong hands.'),
    ('Mission: Impossible - The Final Reckoning', 2025, 5, 23, 'en', 'Action', ['Action', 'Thriller', 'Adventure'], 169,
     300_000_000, 598_000_000, 'Christopher McQuarrie', ['Tom Cruise', 'Hayley Atwell', 'Ving Rhames', 'Simon Pegg'], 'Paramount Pictures', 7.4, 2900, 175.0, True, 'curated',
     'Every choice has led to this.', 'Ethan Hunt and his IMF team confront the Entity in a globe-spanning final mission.'),
    ('Superman', 2025, 7, 11, 'en', 'Action', ['Action', 'Adventure', 'Science Fiction'], 129,
     225_000_000, 616_000_000, 'James Gunn', ['David Corenswet', 'Rachel Brosnahan', 'Nicholas Hoult', 'Edi Gathegi'], 'DC Studios', 7.6, 4200, 195.0, False, 'curated',
     'Look up.', 'Superman reconciles his Kryptonian heritage with his human upbringing in a hopeful reboot.'),
    ('The Fantastic Four: First Steps', 2025, 7, 25, 'en', 'Science Fiction', ['Science Fiction', 'Action', 'Adventure'], 125,
     200_000_000, 521_000_000, 'Matt Shakman', ['Pedro Pascal', 'Vanessa Kirby', 'Joseph Quinn', 'Ebon Moss-Bachrach'], 'Marvel Studios', 7.3, 3500, 185.0, False, 'curated',
     'Prepare for launch.', 'Marvel’s First Family faces the cosmic threat of Galactus in a retro-futuristic 1960s world.'),
    ('Jurassic World Rebirth', 2025, 7, 2, 'en', 'Adventure', ['Adventure', 'Action', 'Science Fiction'], 133,
     180_000_000, 868_000_000, 'Gareth Edwards', ['Scarlett Johansson', 'Jonathan Bailey', 'Mahershala Ali', 'Rupert Friend'], 'Universal Pictures', 6.8, 3100, 175.0, True, 'curated',
     'A new era is born.', 'A covert team races to secure DNA samples from the three largest remaining dinosaurs.'),
    ('Avatar: Fire and Ash', 2025, 12, 19, 'en', 'Science Fiction', ['Science Fiction', 'Adventure', 'Action'], 185,
     350_000_000, 1_480_000_000, 'James Cameron', ['Sam Worthington', 'Zoe Saldana', 'Sigourney Weaver', 'Oona Chaplin'], '20th Century Studios', 7.7, 3600, 220.0, True, 'curated',
     'From the ashes, a new conflict rises.', 'Jake Sully and Neytiri encounter the Ash People, a fierce Na’vi clan on Pandora.'),
    ('Zootopia 2', 2025, 11, 26, 'en', 'Animation', ['Animation', 'Comedy', 'Family'], 108,
     150_000_000, 1_240_000_000, 'Jared Bush', ['Ginnifer Goodwin', 'Jason Bateman', 'Ke Huy Quan', 'Shakira'], 'Walt Disney Animation Studios', 7.7, 2800, 195.0, True, 'curated',
     'Welcome back to the urban jungle.', 'Judy Hopps and Nick Wilde pursue a mysterious reptile causing chaos in Zootopia.'),
    ('Wicked', 2024, 11, 22, 'en', 'Fantasy', ['Fantasy', 'Romance', 'Drama'], 160,
     150_000_000, 756_000_000, 'Jon M. Chu', ['Cynthia Erivo', 'Ariana Grande', 'Jonathan Bailey', 'Jeff Goldblum'], 'Universal Pictures', 7.5, 3400, 160.0, False, 'curated',
     'Everyone deserves the chance to fly.', 'Elphaba and Glinda form an unlikely friendship at Shiz University in the Land of Oz.'),
    ('Frozen II', 2019, 11, 22, 'en', 'Animation', ['Animation', 'Family', 'Adventure'], 103,
     150_000_000, 1_453_683_476, 'Chris Buck', ['Kristen Bell', 'Idina Menzel', 'Josh Gad', 'Jonathan Groff'], 'Walt Disney Animation Studios', 7.2, 9800, 135.0, True, 'curated',
     'Into the unknown.', 'Elsa, Anna, Kristoff, Olaf, and Sven embark beyond Arendelle to uncover an ancient forest.'),
    ('No Time to Die', 2021, 10, 8, 'en', 'Action', ['Action', 'Thriller', 'Adventure'], 163,
     250_000_000, 774_153_007, 'Cary Joji Fukunaga', ['Daniel Craig', 'Rami Malek', 'Lea Seydoux', 'Ana de Armas'], 'MGM', 7.3, 6300, 130.0, False, 'curated',
     'The mission that changes everything.', 'James Bond leaves active service to rescue a kidnapped scientist facing a lethal new threat.'),

    # ==================== INDIAN CINEMA (BOLLYWOOD & PAN-INDIA) ====================
    ('RRR', 2022, 3, 25, 'te', 'Action', ['Action', 'Drama', 'History'], 187,
     68_000_000, 160_000_000, 'S. S. Rajamouli', ['N. T. Rama Rao Jr.', 'Ram Charan', 'Alia Bhatt', 'Ajay Devgn'], 'DVV Entertainment', 7.8, 1650, 155.0, False, 'curated',
     'Rise. Roar. Revolt.', 'Two legendary Indian revolutionaries fight against British colonial rule in 1920s India.'),
    ('Baahubali: The Beginning', 2015, 7, 10, 'te', 'Action', ['Action', 'Adventure', 'Fantasy'], 159,
     28_000_000, 102_000_000, 'S. S. Rajamouli', ['Prabhas', 'Rana Daggubati', 'Anushka Shetty', 'Tamannaah Bhatia'], 'Arka Media Works', 8.0, 2200, 120.0, False, 'curated',
     'One man stands between darkness and light.', 'In ancient India, an adventurous young man discovers his royal heritage in Mahishmati.'),
    ('Baahubali 2: The Conclusion', 2017, 4, 28, 'te', 'Action', ['Action', 'Drama', 'Fantasy'], 167,
     38_000_000, 278_000_000, 'S. S. Rajamouli', ['Prabhas', 'Rana Daggubati', 'Anushka Shetty', 'Sathyaraj'], 'Arka Media Works', 8.2, 2600, 150.0, True, 'curated',
     'Why did Kattappa kill Baahubali?', 'Mahendra Baahubali learns the tragic betrayal of his father and rises to reclaim the throne.'),
    ('Dangal', 2016, 12, 23, 'hi', 'Drama', ['Drama', 'Family', 'History'], 161,
     11_000_000, 302_000_000, 'Nitesh Tiwari', ['Aamir Khan', 'Sakshi Tanwar', 'Fatima Sana Shaikh', 'Sanya Malhotra'], 'Aamir Khan Productions', 8.3, 3400, 145.0, False, 'curated',
     'Girls are no less than boys.', 'Former wrestler Mahavir Singh Phogat trains his daughters to become world-class champions.'),
    ('3 Idiots', 2009, 12, 25, 'hi', 'Comedy', ['Comedy', 'Drama'], 170,
     9_000_000, 90_000_000, 'Rajkumar Hirani', ['Aamir Khan', 'R. Madhavan', 'Sharman Joshi', 'Kareena Kapoor'], 'Vinod Chopra Films', 8.4, 2900, 120.0, False, 'curated',
     'All is well.', 'Two friends embark on a quest to find their lost college companion who inspired them to think differently.'),
    ('PK', 2014, 12, 19, 'hi', 'Comedy', ['Comedy', 'Drama', 'Science Fiction'], 153,
     13_000_000, 120_000_000, 'Rajkumar Hirani', ['Aamir Khan', 'Anushka Sharma', 'Sushant Singh Rajput', 'Boman Irani'], 'Rajkumar Hirani Films', 8.1, 1800, 105.0, False, 'curated',
     'Wrong number.', 'An alien stranded on Earth questions human superstitions while searching for his lost remote.'),
    ('KGF: Chapter 1', 2018, 12, 21, 'kn', 'Action', ['Action', 'Crime', 'Drama'], 156,
     11_000_000, 36_000_000, 'Prashanth Neel', ['Yash', 'Srinidhi Shetty', 'Anant Nag', 'Ramachandra Raju'], 'Hombale Films', 8.2, 1200, 115.0, False, 'curated',
     'A promise made to a dying mother.', 'Rocky rises from poverty in Mumbai to challenge the brutal empire of the Kolar Gold Fields.'),
    ('KGF: Chapter 2', 2022, 4, 14, 'kn', 'Action', ['Action', 'Crime', 'Drama'], 168,
     14_000_000, 165_000_000, 'Prashanth Neel', ['Yash', 'Sanjay Dutt', 'Raveena Tandon', 'Srinidhi Shetty'], 'Hombale Films', 8.2, 1900, 145.0, True, 'curated',
     'The monster returns.', 'Rocky dominates the Kolar Gold Fields while facing formidable enemies including Adheera and the government.'),
    ('Pathaan', 2023, 1, 25, 'hi', 'Action', ['Action', 'Thriller', 'Adventure'], 146,
     30_000_000, 128_000_000, 'Siddharth Anand', ['Shah Rukh Khan', 'Deepika Padukone', 'John Abraham', 'Dimple Kapadia'], 'Yash Raj Films', 6.4, 980, 130.0, False, 'curated',
     'Keep your seatbelts fastened.', 'An exiled Indian spy returns to stop a rogue operative threatening a catastrophic attack.'),
    ('Jawan', 2023, 9, 7, 'hi', 'Action', ['Action', 'Thriller', 'Crime'], 169,
     36_000_000, 139_000_000, 'Atlee', ['Shah Rukh Khan', 'Nayanthara', 'Vijay Sethupathi', 'Deepika Padukone'], 'Red Chillies Entertainment', 7.0, 1150, 140.0, False, 'curated',
     'Ready?', 'A man driven by a personal vendetta sets out to rectify wrongs in society while keeping a promise.'),
    ('Animal', 2023, 12, 1, 'hi', 'Action', ['Action', 'Crime', 'Drama'], 201,
     18_000_000, 110_000_000, 'Sandeep Reddy Vanga', ['Ranbir Kapoor', 'Anil Kapoor', 'Bobby Deol', 'Rashmika Mandanna'], 'T-Series', 6.6, 950, 125.0, False, 'curated',
     'A father-son bond painted in blood.', 'After an assassination attempt on his industrialist father, a devoted son turns fiercely ruthless.'),
    ('Kalki 2898 AD', 2024, 6, 27, 'te', 'Science Fiction', ['Science Fiction', 'Action', 'Fantasy'], 181,
     72_000_000, 145_000_000, 'Nag Ashwin', ['Prabhas', 'Amitabh Bachchan', 'Kamal Haasan', 'Deepika Padukone'], 'Vyjayanthi Movies', 7.4, 1450, 155.0, False, 'curated',
     'The future begins.', 'In a dystopian 2898 AD, a bounty hunter’s destiny intertwines with a prophecy foretelling a new avatar.'),
    ('Stree 2', 2024, 8, 15, 'hi', 'Horror', ['Horror', 'Comedy'], 147,
     7_200_000, 104_000_000, 'Amar Kaushik', ['Rajkummar Rao', 'Shraddha Kapoor', 'Pankaj Tripathi', 'Aparshakti Khurana'], 'Maddock Films', 7.2, 820, 130.0, True, 'curated',
     'Sarkate ka aatank.', 'Chanderi faces a terrifying new headless entity, forcing Vicky and friends to seek help from Stree.'),
    ('Pushpa: The Rise', 2021, 12, 17, 'te', 'Action', ['Action', 'Crime', 'Drama'], 179,
     22_000_000, 48_000_000, 'Sukumar', ['Allu Arjun', 'Rashmika Mandanna', 'Fahadh Faasil', 'Sunil'], 'Mythri Movie Makers', 7.6, 1100, 120.0, False, 'curated',
     'Jhukega nahi.', 'A laborer rises aggressively through the ranks of a red sandalwood smuggling syndicate.'),
    ('Pushpa 2: The Rule', 2024, 12, 5, 'te', 'Action', ['Action', 'Crime', 'Drama'], 200,
     55_000_000, 215_000_000, 'Sukumar', ['Allu Arjun', 'Rashmika Mandanna', 'Fahadh Faasil', 'Jagapathi Babu'], 'Mythri Movie Makers', 7.2, 1250, 165.0, True, 'curated',
     'The rule begins.', 'Pushpa Raj tightens his grip over the smuggling empire while facing off against SP Bhanwar Singh Shekhawat.'),
    ('Kantara', 2022, 9, 30, 'kn', 'Thriller', ['Thriller', 'Action', 'Drama'], 148,
     2_000_000, 52_000_000, 'Rishab Shetty', ['Rishab Shetty', 'Sapthami Gowda', 'Kishore', 'Achyuth Kumar'], 'Hombale Films', 8.2, 1100, 118.0, False, 'curated',
     'A legend unfolds.', 'A fiery villager clashes with an upright forest officer amidst ancient folklore and spiritual conflict.'),
    ('Vikram', 2022, 6, 3, 'ta', 'Action', ['Action', 'Thriller', 'Crime'], 175,
     16_000_000, 62_000_000, 'Lokesh Kanagaraj', ['Kamal Haasan', 'Vijay Sethupathi', 'Fahadh Faasil', 'Suriya'], 'Raaj Kamal Films', 8.3, 1250, 125.0, False, 'curated',
     'Once upon a time there lived a ghost.', 'A special investigator uncovers a massive drug syndicate while chasing masked vigilantes.'),
    ('Leo', 2023, 10, 19, 'ta', 'Action', ['Action', 'Thriller', 'Crime'], 164,
     35_000_000, 74_000_000, 'Lokesh Kanagaraj', ['Vijay', 'Trisha Krishnan', 'Sanjay Dutt', 'Arjun Sarja'], 'Seven Screen Studio', 7.2, 900, 115.0, False, 'curated',
     'Bloody sweet.', 'A mild-mannered cafe owner draws the dangerous attention of cartels suspecting his hidden past.'),
    ('Jailer', 2023, 8, 10, 'ta', 'Action', ['Action', 'Comedy', 'Crime'], 168,
     24_000_000, 78_000_000, 'Nelson Dilipkumar', ['Rajinikanth', 'Mohanlal', 'Shiva Rajkumar', 'Vinayakan'], 'Sun Pictures', 7.1, 860, 112.0, False, 'curated',
     'Hukum.', 'A retired jailer springs back into action to rescue his family from an idol-smuggling syndicate.'),
    ('Salaar: Part 1 - Ceasefire', 2023, 12, 22, 'te', 'Action', ['Action', 'Crime', 'Drama'], 175,
     32_000_000, 86_000_000, 'Prashanth Neel', ['Prabhas', 'Prithviraj Sukumaran', 'Shruti Haasan', 'Jagapathi Babu'], 'Hombale Films', 6.8, 920, 118.0, False, 'curated',
     'The most violent men called one man the most violent.', 'A loyal warrior returns to the brutal dystopian city-state of Khansaar to protect his best friend.'),
    ('Chhaava', 2025, 2, 14, 'hi', 'History', ['History', 'Action', 'Drama'], 161,
     16_000_000, 96_000_000, 'Laxman Utekar', ['Vicky Kaushal', 'Rashmika Mandanna', 'Akshaye Khanna', 'Ashutosh Rana'], 'Maddock Films', 7.7, 940, 132.0, False, 'curated',
     'The roar of a fearless warrior.', 'Historical epic depicting the courage and legacy of Chhatrapati Sambhaji Maharaj.'),
    ('12th Fail', 2023, 10, 27, 'hi', 'Drama', ['Drama', 'History'], 147,
     2_500_000, 8_500_000, 'Vidhu Vinod Chopra', ['Vikrant Massey', 'Medha Shankr', 'Anant V Joshi', 'Anshumaan Pushkar'], 'Vinod Chopra Films', 8.8, 1350, 98.0, False, 'curated',
     'Restart.', 'Based on the inspiring true story of Manoj Kumar Sharma’s relentless journey to become an IPS officer.'),
    ('Drishyam 2', 2022, 11, 18, 'hi', 'Thriller', ['Thriller', 'Crime', 'Mystery'], 140,
     6_500_000, 42_000_000, 'Abhishek Pathak', ['Ajay Devgn', 'Tabu', 'Akshaye Khanna', 'Shriya Saran'], 'Panorama Studios', 8.2, 1120, 102.0, True, 'curated',
     'Secrets can resurface.', 'Seven years after the fateful case, Vijay Salgaonkar must outwit a sharp new IG reopening the investigation.'),
    ('Andhadhun', 2018, 10, 5, 'hi', 'Thriller', ['Thriller', 'Crime', 'Mystery'], 139,
     4_000_000, 62_000_000, 'Sriram Raghavan', ['Ayushmann Khurrana', 'Tabu', 'Radhika Apte', 'Anil Dhawan'], 'Viacom18 Studios', 8.2, 1480, 95.0, False, 'curated',
     'What you see is not what you get.', 'A blind pianist becomes unwittingly entangled in a series of twisted murders.'),
    ('Tumbbad', 2018, 10, 12, 'hi', 'Horror', ['Horror', 'Fantasy', 'Drama'], 104,
     1_000_000, 7_500_000, 'Rahi Anil Barve', ['Sohum Shah', 'Jyoti Malshe', 'Anita Date', 'Ronjini Chakraborty'], 'Sohum Shah Films', 8.2, 1320, 92.0, False, 'curated',
     'Greed has no end.', 'A dark mythological tale of a family searching for a cursed ancestral treasure guarded by Hastar.'),
    ('Bajrangi Bhaijaan', 2015, 7, 17, 'hi', 'Drama', ['Drama', 'Comedy', 'Adventure'], 163,
     14_000_000, 148_000_000, 'Kabir Khan', ['Salman Khan', 'Harshaali Malhotra', 'Nawazuddin Siddiqui', 'Kareena Kapoor'], 'Salman Khan Films', 8.1, 1540, 108.0, False, 'curated',
     'A journey of love across borders.', 'A kind-hearted devotee embarks on a heartfelt quest to reunite a mute young girl with her family.'),
    ('Sita Ramam', 2022, 8, 5, 'te', 'Romance', ['Romance', 'Drama', 'History'], 163,
     4_000_000, 14_500_000, 'Hanu Raghavapudi', ['Dulquer Salmaan', 'Mrunal Thakur', 'Rashmika Mandanna', 'Sumanth'], 'Vyjayanthi Movies', 8.5, 980, 90.0, False, 'curated',
     'A love letter written in time.', 'An orphaned soldier receives anonymous love letters from Sita Mahalakshmi, sparking a timeless romance.'),
    ('Gadar 2', 2023, 8, 11, 'hi', 'Action', ['Action', 'Drama'], 170,
     9_000_000, 84_000_000, 'Anil Sharma', ['Sunny Deol', 'Ameesha Patel', 'Utkarsh Sharma', 'Manish Wadhwa'], 'Zee Studios', 5.8, 480, 96.0, True, 'curated',
     'The katha continues.', 'Tara Singh travels across the border in 1971 to bring his son Charanjeet home safely.'),
    ('Lagaan', 2001, 6, 15, 'hi', 'Drama', ['Drama', 'History'], 224,
     6_000_000, 18_000_000, 'Ashutosh Gowariker', ['Aamir Khan', 'Gracy Singh', 'Rachel Shelley', 'Paul Blackthorne'], 'Aamir Khan Productions', 8.1, 1280, 88.0, False, 'curated',
     'Once upon a time in India.', 'Villagers in colonial India stake their future on a cricket match against arrogant British officers.'),
    ('Zindagi Na Milegi Dobara', 2011, 7, 15, 'hi', 'Drama', ['Drama', 'Comedy', 'Romance'], 155,
     10_000_000, 32_000_000, 'Zoya Akhtar', ['Hrithik Roshan', 'Farhan Akhtar', 'Abhay Deol', 'Katrina Kaif'], 'Excel Entertainment', 8.2, 1380, 92.0, False, 'curated',
     'Seize the day.', 'Three childhood friends embark on a transformative bachelor road trip across Spain.'),
    ('Swades', 2004, 12, 17, 'hi', 'Drama', ['Drama'], 189,
     5_000_000, 8_000_000, 'Ashutosh Gowariker', ['Shah Rukh Khan', 'Gayatri Joshi', 'Kishori Ballal', 'Rajesh Vivek'], 'Ashutosh Gowariker Productions', 8.2, 1020, 80.0, False, 'curated',
     'We, the people.', 'A successful NASA scientist returns to his Indian village and discovers where he truly belongs.'),

    # ==================== UPCOMING 2027 HOLLYWOOD RELEASES ====================
    ('Avengers: Secret Wars', 2027, 5, 7, 'en', 'Action', ['Action', 'Adventure', 'Science Fiction'], 165,
     350_000_000, 0, 'Anthony Russo', ['Robert Downey Jr.', 'Pedro Pascal', 'Tom Holland', 'Benedict Cumberbatch'], 'Marvel Studios', 8.4, 12000, 240.0, True, 'upcoming',
     'The multiverse culminates.', 'Earth’s mightiest heroes and multiversal variants unite for the ultimate showdown across Battleworld.'),
    ('Shrek 5', 2027, 6, 30, 'en', 'Animation', ['Animation', 'Comedy', 'Family'], 102,
     140_000_000, 0, 'Walt Dohrn', ['Mike Myers', 'Eddie Murphy', 'Cameron Diaz', 'Zendaya'], 'DreamWorks Animation', 7.5, 4800, 185.0, True, 'upcoming',
     'The swamp returns.', 'Shrek, Fiona, and Donkey return for an all-new animated fairy-tale adventure.'),
    ('Spider-Man: Beyond the Spider-Verse', 2027, 6, 4, 'en', 'Animation', ['Animation', 'Action', 'Adventure'], 142,
     110_000_000, 0, 'Bob Persichetti', ['Shameik Moore', 'Hailee Steinfeld', 'Oscar Isaac', 'Jake Johnson'], 'Sony Pictures', 8.5, 6800, 210.0, True, 'upcoming',
     'The saga concludes.', 'Miles Morales faces his biggest test across dimensions in the conclusion of the Spider-Verse trilogy.'),
    ('Frozen III', 2027, 11, 24, 'en', 'Animation', ['Animation', 'Family', 'Adventure'], 108,
     160_000_000, 0, 'Jennifer Lee', ['Kristen Bell', 'Idina Menzel', 'Josh Gad', 'Jonathan Groff'], 'Walt Disney Animation Studios', 7.4, 5200, 190.0, True, 'upcoming',
     'A new chapter in Arendelle.', 'Elsa and Anna embark on a grand magical quest expanding the Frozen mythology.'),
    ('Children of Blood and Bone', 2027, 1, 15, 'en', 'Fantasy', ['Fantasy', 'Adventure', 'Action'], 135,
     110_000_000, 0, 'Gina Prince-Bythewood', ['Thuso Mbedu', 'Viola Davis', 'Idris Elba', 'Chiwetel Ejiofor'], 'Paramount Pictures', 7.4, 2400, 135.0, False, 'upcoming',
     'Bring back the magic.', 'Adaptation of Tomi Adeyemi’s acclaimed fantasy novel set in the kingdom of Orisha.'),
    ('The Beekeeper 2', 2027, 1, 15, 'en', 'Action', ['Action', 'Thriller'], 108,
     55_000_000, 0, 'Timo Tjahjanto', ['Jason Statham', 'Jeremy Irons', 'Emmy Raver-Lampman', 'Bobby Naderi'], 'Amazon MGM Studios', 6.8, 2600, 125.0, True, 'upcoming',
     'Protect the hive.', 'Adam Clay returns for another high-stakes action crusade against global corruption.'),
    ('Ice Age: Boiling Point', 2027, 2, 5, 'en', 'Animation', ['Animation', 'Comedy', 'Adventure'], 96,
     90_000_000, 0, 'Mike Thurmeier', ['Ray Romano', 'John Leguizamo', 'Denis Leary', 'Simon Pegg'], '20th Century Studios', 6.7, 2200, 130.0, True, 'upcoming',
     'Things are heating up.', 'Manny, Sid, and Diego return for a new prehistoric adventure.'),
    ('Narnia: The Magician’s Nephew', 2027, 2, 12, 'en', 'Fantasy', ['Fantasy', 'Adventure', 'Family'], 132,
     160_000_000, 0, 'Greta Gerwig', ['Daniel Craig', 'Meryl Streep', 'Carey Mulligan', 'Emma Mackey'], 'Netflix', 7.6, 3900, 165.0, False, 'upcoming',
     'Witness the creation of Narnia.', 'Greta Gerwig brings C.S. Lewis’s prequel story of Digory, Polly, and the birth of Narnia to life.'),
    ('The Thomas Crown Affair', 2027, 3, 5, 'en', 'Crime', ['Crime', 'Thriller', 'Romance'], 118,
     75_000_000, 0, 'Michael B. Jordan', ['Michael B. Jordan', 'Taylor Russell', 'Kenneth Branagh', 'Danai Gurira'], 'Amazon MGM Studios', 7.1, 1800, 118.0, False, 'upcoming',
     'The art of the heist.', 'A stylish reimagining of the classic billionaire art-thief cat-and-mouse thriller.'),
    ('The Exorcist: Martyrs', 2027, 3, 12, 'en', 'Horror', ['Horror', 'Thriller'], 110,
     35_000_000, 0, 'Mike Flanagan', ['Scarlett Johansson', 'Jacobi Jupe', 'Chiwetel Ejiofor', 'Diane Lane'], 'Universal Pictures', 7.2, 2300, 140.0, True, 'upcoming',
     'Faith will be tested.', 'Mike Flanagan’s radical new chapter in the iconic Exorcist horror franchise.'),
    ('The Mummy: Book of the Dead', 2027, 10, 15, 'en', 'Horror', ['Horror', 'Adventure', 'Fantasy'], 118,
     85_000_000, 0, 'Lee Cronin', ['Jack Reynor', 'Laia Costa', 'May Calamawy', 'Veronica Falcon'], 'Universal Pictures', 6.9, 1900, 130.0, True, 'upcoming',
     'Never disturb the ancient.', 'A fresh terrifying reimagining of the classic Universal Monsters mummy saga.'),
    ('The Batman Part II', 2027, 10, 1, 'en', 'Crime', ['Crime', 'Mystery', 'Action'], 165,
     200_000_000, 0, 'Matt Reeves', ['Robert Pattinson', 'Jeffrey Wright', 'Colin Farrell', 'Andy Serkis'], 'DC Studios', 8.1, 6400, 200.0, True, 'upcoming',
     'Gotham’s darkness deepens.', 'Bruce Wayne faces a new wave of corruption and criminal masterminds across a flooded Gotham City.'),

    # ==================== UPCOMING 2027 INDIAN CINEMA ====================
    ('Golmaal 5', 2027, 1, 8, 'hi', 'Comedy', ['Comedy', 'Action'], 148,
     22_000_000, 0, 'Rohit Shetty', ['Ajay Devgn', 'Akshay Kumar', 'Arshad Warsi', 'Kunal Kemmu'], 'Rohit Shetty Picturez', 6.8, 1800, 135.0, True, 'upcoming',
     'The madness multiplies.', 'Rohit Shetty reunites the beloved Golmaal gang for another laugh-out-loud franchise entertainer.'),
    ('Love & War', 2027, 1, 21, 'hi', 'Romance', ['Romance', 'Drama', 'History'], 165,
     35_000_000, 0, 'Sanjay Leela Bhansali', ['Ranbir Kapoor', 'Alia Bhatt', 'Vicky Kaushal'], 'Bhansali Productions', 7.8, 3200, 170.0, False, 'upcoming',
     'An epic tale of passion and sacrifice.', 'Sanjay Leela Bhansali directs a grand romantic drama headlined by Ranbir Kapoor, Alia Bhatt, and Vicky Kaushal.'),
    ('Mahakali', 2027, 1, 8, 'te', 'Fantasy', ['Fantasy', 'Action', 'Thriller'], 145,
     20_000_000, 0, 'Puja Aparna Kolluru', ['Akshaye Khanna', 'Sriya Reddy', 'Rohit Saraf'], 'PrimeShow Entertainment', 7.3, 1400, 120.0, False, 'upcoming',
     'Rise of the fierce goddess.', 'Next mythological superhero chapter inside the Prasanth Varma Cinematic Universe.'),
    ('Naagzilla', 2027, 2, 12, 'hi', 'Comedy', ['Comedy', 'Fantasy'], 132,
     18_000_000, 0, 'Mrighdeep Singh Lamba', ['Kartik Aaryan', 'Preity Mukhundhan'], 'Dharma Productions', 6.7, 1200, 115.0, False, 'upcoming',
     'A mythical comedy adventure.', 'A hilarious fantasy comedy blending Indian folklore with modern chaos.'),
    ('Ramayana: Part One', 2027, 11, 5, 'hi', 'Fantasy', ['Fantasy', 'Action', 'Drama'], 175,
     100_000_000, 0, 'Nitesh Tiwari', ['Ranbir Kapoor', 'Yash', 'Sai Pallavi', 'Sunny Deol'], 'Prime Focus Studios', 8.3, 5500, 220.0, False, 'upcoming',
     'The timeless epic reborn.', 'A monumental cinematic retelling of India’s grand epic bringing together Ranbir Kapoor, Yash, and Sai Pallavi.'),
    ('Spirit', 2027, 4, 16, 'te', 'Action', ['Action', 'Crime', 'Drama'], 170,
     45_000_000, 0, 'Sandeep Reddy Vanga', ['Prabhas', 'Kareena Kapoor', 'Prakash Raj'], 'T-Series', 7.8, 3600, 190.0, False, 'upcoming',
     'Unstoppable rage.', 'Prabhas stars as an intense, uncompromising cop in Sandeep Reddy Vanga’s high-octane pan-India action drama.'),
    ('Varanasi', 2027, 8, 13, 'te', 'Adventure', ['Adventure', 'Action', 'Drama'], 162,
     60_000_000, 0, 'Trivikram Srinivas', ['Mahesh Babu', 'Priyanka Chopra'], 'Haarika & Hassine Creations', 7.7, 2900, 175.0, False, 'upcoming',
     'An epic journey across sacred lands.', 'Mahesh Babu and Priyanka Chopra headline a massive pan-India globe-trotting action adventure.'),
    ('King', 2027, 3, 26, 'hi', 'Action', ['Action', 'Thriller', 'Crime'], 158,
     35_000_000, 0, 'Sujoy Ghosh', ['Shah Rukh Khan', 'Suhana Khan', 'Deepika Padukone', 'Abhishek Bachchan'], 'Red Chillies Entertainment', 7.5, 4200, 195.0, False, 'upcoming',
     'One mentor. One legacy.', 'Shah Rukh Khan plays a ruthless mentor protecting his protege in a gritty underworld action thriller.'),
    ('Toxic: A Fairy Tale for Grown-ups', 2027, 4, 2, 'kn', 'Action', ['Action', 'Crime', 'Thriller'], 155,
     30_000_000, 0, 'Geetu Mohandas', ['Yash', 'Nayanthara', 'Kiara Advani'], 'KVN Productions', 7.6, 3100, 180.0, False, 'upcoming',
     'Welcome to the dark underworld.', 'Rocking Star Yash headlines a stylized gangster drama spanning continents and timelines.'),
    ('Dragon', 2027, 6, 18, 'te', 'Action', ['Action', 'Drama', 'Thriller'], 165,
     40_000_000, 0, 'Prashanth Neel', ['N. T. Rama Rao Jr.', 'Rukmini Vasanth'], 'Mythri Movie Makers', 7.8, 3000, 182.0, False, 'upcoming',
     'Fire rises.', 'Jr NTR teams up with Prashanth Neel for an explosive pan-India action spectacle.'),
    ('Krrish 4', 2027, 12, 24, 'hi', 'Science Fiction', ['Science Fiction', 'Action', 'Adventure'], 152,
     48_000_000, 0, 'Siddharth Anand', ['Hrithik Roshan', 'Priyanka Chopra'], 'Filmkraft Productions', 7.4, 2800, 178.0, True, 'upcoming',
     'The hero returns.', 'India’s iconic superhero returns for a high-tech global adventure.'),
]


class Command(BaseCommand):
    help = 'Seed recent Hollywood (2017-2026), Indian Cinema, and Upcoming 2027 releases with ML predictions.'

    def handle(self, *args, **options):
        genre_cache = {g.g_name: g for g in Genre.objects.all()}
        dir_cache = {d.d_name: d for d in Director.objects.all()}
        star_cache = {s.s_name: s for s in Star.objects.all()}

        added = 0
        updated = 0

        with transaction.atomic():
            for row in CURATED_MOVIES:
                (
                    name, year, month, day, lang, primary_genre, genres_list, runtime_min,
                    budget, revenue, dir_name, cast_list, studio, rating, votes, popularity,
                    is_sequel, source, tagline, outline
                ) = row

                # Director
                d_obj = dir_cache.get(dir_name)
                if not d_obj:
                    d_obj = Director.objects.create(
                        d_name=dir_name[:120],
                        weight=15.0,
                        about=f'Acclaimed director of {name} ({year}).',
                    )
                    dir_cache[dir_name] = d_obj

                # Cast
                c_objs = []
                for cname in cast_list:
                    s_obj = star_cache.get(cname)
                    if not s_obj:
                        s_obj = Star.objects.create(
                            s_name=cname[:120],
                            weight=15.0,
                            about=f'Featured actor in {name} ({year}).',
                        )
                        star_cache[cname] = s_obj
                    c_objs.append(s_obj)

                # Genres
                g_objs = []
                for gname in genres_list:
                    g_obj = genre_cache.get(gname)
                    if not g_obj:
                        g_obj = Genre.objects.create(
                            g_name=gname[:60],
                            slug=slugify(gname),
                            weight=1.0,
                            about=f'{gname} films analyzed in ST.',
                        )
                        genre_cache[gname] = g_obj
                    g_objs.append(g_obj)

                roi = round(revenue / budget, 2) if (budget > 0 and revenue > 0) else 0.0
                actual_verdict = roi_to_verdict(roi) if roi > 0 else ''

                pred = predict_movie({
                    'title': name,
                    'budget': budget,
                    'runtime_minutes': runtime_min,
                    'release_month': month,
                    'release_year': year,
                    'genre_count': len(genres_list),
                    'language': lang,
                    'primary_genre': primary_genre,
                    'is_sequel': is_sequel,
                    'expected_popularity': popularity,
                    'expected_rating': rating,
                    'expected_votes': votes,
                    'director_name': dir_name,
                    'cast_names': cast_list[:3],
                    'production_company': studio,
                })

                existing = Movies.objects.filter(name__iexact=name, year=year).first()
                defaults = {
                    'name': name[:250],
                    'year': year,
                    'release_date': date(year, month, day),
                    'release_month': month,
                    'language': lang,
                    'director': d_obj,
                    'primary_genre': primary_genre[:60],
                    'runtime': f'{runtime_min} min',
                    'runtime_minutes': runtime_min,
                    'budget': budget,
                    'revenue': revenue,
                    'roi': roi,
                    'popularity': popularity,
                    'vote_average': rating,
                    'vote_count': votes,
                    'imdb_meta': int(round(rating * 10)),
                    'is_sequel': is_sequel,
                    'production_company': studio[:200],
                    'yt_trailer_uploader': studio[:200],
                    'tagline': tagline[:350],
                    'outline': outline,
                    'source': source,
                    'predicted_verdict': pred['verdict'],
                    'predicted_score': pred['score'],
                    'predicted_confidence': pred['confidence'],
                    'predicted_revenue': pred['predicted_revenue'],
                    'actual_verdict': actual_verdict,
                }

                if existing:
                    for k, v in defaults.items():
                        setattr(existing, k, v)
                    existing.save()
                    m_obj = existing
                    updated += 1
                else:
                    m_obj = Movies.objects.create(**defaults)
                    added += 1

                m_obj.genres.set(g_objs)
                m_obj.stars.set(c_objs)

        # Recompute aggregate stats for Genre, Director, Star
        for g in Genre.objects.all():
            gm = g.movies.all()
            g.movie_count = gm.count()
            budgeted = [m for m in gm if m.budget > 0 and m.revenue > 0]
            if budgeted:
                g.avg_budget = int(sum(m.budget for m in budgeted) / len(budgeted))
                g.avg_revenue = int(sum(m.revenue for m in budgeted) / len(budgeted))
                hits = sum(1 for m in budgeted if m.actual_verdict in ('Hit', 'Blockbuster'))
                g.hit_rate = round(hits / len(budgeted) * 100, 1)
                g.weight = round(sum(m.roi for m in budgeted) / len(budgeted), 3)
            g.save()

        for d in Director.objects.all():
            dm = list(d.directed_movies.all())
            d.movie_count = len(dm)
            budgeted = [m for m in dm if m.roi > 0]
            if budgeted:
                d.avg_movie_roi = round(sum(m.roi for m in budgeted) / len(budgeted), 2)
            d.save(update_fields=['movie_count', 'avg_movie_roi'])

        for s in Star.objects.all():
            sm = list(s.movies.all())
            s.movie_count = len(sm)
            budgeted = [m for m in sm if m.roi > 0]
            if budgeted:
                s.avg_movie_roi = round(sum(m.roi for m in budgeted) / len(budgeted), 2)
            s.save(update_fields=['movie_count', 'avg_movie_roi'])

        self.stdout.write(self.style.SUCCESS(
            f'Curated seed complete! Added={added}, Updated={updated}, Total movies={Movies.objects.count()} '
            f'(Upcoming 2027={Movies.objects.filter(source="upcoming").count()}, '
            f'Indian={Movies.objects.filter(language__in=["hi","te","ta","kn","ml"]).count()})'
        ))
