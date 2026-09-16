"""The seed catalogue: real Hindi song METADATA only.

No lyrics, no audio and no mood scores live here - those are produced by the
preprocessing pipeline from the Genius API, the iTunes preview API and the AI
models. `genre` and `tags` are editorial catalogue facts (the kind a music
library ships with) and feed ONLY the small genre-compatibility term of the
recommendation score.
"""

# (title, artist, album, year, genre, tags)
CATALOGUE = [
    # ---------------- Romantic ----------------
    ("Agar Tum Saath Ho", "Arijit Singh, Alka Yagnik", "Tamasha", 2015, "Romantic", ["romantic", "sad", "calm"]),
    ("Tum Hi Ho", "Arijit Singh", "Aashiqui 2", 2013, "Romantic", ["romantic", "sad"]),
    ("Raabta", "Arijit Singh", "Agent Vinod", 2012, "Romantic", ["romantic", "calm"]),
    ("Pehla Nasha", "Udit Narayan, Sadhana Sargam", "Jo Jeeta Wohi Sikandar", 1992, "Romantic", ["romantic", "happy", "nostalgic"]),
    ("Tujhe Dekha To", "Kumar Sanu, Lata Mangeshkar", "Dilwale Dulhania Le Jayenge", 1995, "Romantic", ["romantic", "nostalgic", "happy"]),
    ("Kabira", "Arijit Singh, Harshdeep Kaur", "Yeh Jawaani Hai Deewani", 2013, "Romantic", ["romantic", "nostalgic", "calm"]),
    ("Tera Ban Jaunga", "Akhil Sachdeva, Tulsi Kumar", "Kabir Singh", 2019, "Romantic", ["romantic", "calm"]),
    ("Janam Janam", "Arijit Singh, Antara Mitra", "Dilwale", 2015, "Romantic", ["romantic", "calm"]),
    ("Zara Zara", "Bombay Jayashri", "Rehnaa Hai Terre Dil Mein", 2001, "Romantic", ["romantic", "calm", "nostalgic"]),
    ("Tum Se Hi", "Mohit Chauhan", "Jab We Met", 2007, "Romantic", ["romantic", "calm"]),
    ("Khuda Jaane", "KK, Shilpa Rao", "Bachna Ae Haseeno", 2008, "Romantic", ["romantic"]),
    ("Pehli Nazar Mein", "Atif Aslam", "Race", 2008, "Romantic", ["romantic", "calm"]),
    ("Manwa Laage", "Arijit Singh, Shreya Ghoshal", "Happy New Year", 2014, "Romantic", ["romantic", "calm", "happy"]),
    ("Kesariya", "Arijit Singh", "Brahmastra", 2022, "Romantic", ["romantic", "happy"]),
    ("Apna Bana Le", "Arijit Singh", "Bhediya", 2022, "Romantic", ["romantic", "calm"]),
    ("Heeriye", "Jasleen Royal, Arijit Singh", "Heeriye", 2023, "Romantic", ["romantic", "calm"]),
    ("Tum Kya Mile", "Arijit Singh, Shreya Ghoshal", "Rocky Aur Rani Kii Prem Kahaani", 2023, "Romantic", ["romantic", "happy"]),
    ("Chaleya", "Arijit Singh, Shilpa Rao", "Jawan", 2023, "Romantic", ["romantic", "happy", "dance"]),

    # ---------------- Sad / Breakup ----------------
    ("Channa Mereya", "Arijit Singh", "Ae Dil Hai Mushkil", 2016, "Sad", ["sad", "breakup", "lonely"]),
    ("Kabhi Alvida Naa Kehna", "Sonu Nigam, Alka Yagnik", "Kabhi Alvida Naa Kehna", 2006, "Sad", ["sad", "breakup"]),
    ("Tujhe Bhula Diya", "Mohit Chauhan, Shekhar Ravjiani", "Anjaana Anjaani", 2010, "Sad", ["sad", "breakup", "lonely"]),
    ("Bhula Dena", "Mustafa Zahid", "Aashiqui 2", 2013, "Sad", ["sad", "breakup", "lonely"]),
    ("Phir Le Aya Dil", "Arijit Singh", "Barfi!", 2012, "Sad", ["sad", "calm", "nostalgic"]),
    ("Judaai", "Arijit Singh, Rekha Bhardwaj", "Badlapur", 2015, "Sad", ["sad", "breakup"]),
    ("Ae Dil Hai Mushkil", "Arijit Singh", "Ae Dil Hai Mushkil", 2016, "Sad", ["sad", "romantic", "lonely"]),
    ("Agar Tum Mil Jao", "Shreya Ghoshal", "Zeher", 2005, "Sad", ["sad", "romantic"]),
    ("Tadap Tadap", "KK", "Hum Dil De Chuke Sanam", 1999, "Sad", ["sad", "angry", "breakup"]),
    ("Woh Lamhe", "Atif Aslam", "Zeher", 2005, "Sad", ["sad", "nostalgic"]),
    ("Bheegi Bheegi", "James", "Gangster", 2006, "Sad", ["sad", "lonely", "calm"]),
    ("Main Dhoondne Ko Zamaane Mein", "Arijit Singh", "Heartless", 2014, "Sad", ["sad", "lonely"]),
    ("Khamoshiyan", "Arijit Singh", "Khamoshiyan", 2015, "Sad", ["sad", "romantic", "calm"]),
    ("O Maahi", "Arijit Singh", "Dunki", 2023, "Sad", ["sad", "romantic", "calm"]),

    # ---------------- Happy ----------------
    ("Gallan Goodiyaan", "Shankar Mahadevan, Sukhwinder Singh", "Dil Dhadakne Do", 2015, "Happy", ["happy", "party", "dance"]),
    ("Ilahi", "Arijit Singh", "Yeh Jawaani Hai Deewani", 2013, "Happy", ["happy", "motivational", "calm"]),
    ("Badtameez Dil", "Benny Dayal, Shefali Alvares", "Yeh Jawaani Hai Deewani", 2013, "Happy", ["happy", "party", "dance"]),
    ("Senorita", "Farhan Akhtar, Hrithik Roshan, Abhay Deol", "Zindagi Na Milegi Dobara", 2011, "Happy", ["happy", "dance"]),
    ("Dil Dhadakne Do", "Joi Barua, Shankar Mahadevan", "Zindagi Na Milegi Dobara", 2011, "Happy", ["happy", "motivational"]),
    ("Ude Dil Befikre", "Benny Dayal", "Befikre", 2016, "Happy", ["happy", "energetic", "dance"]),
    ("Nashe Si Chadh Gayi", "Arijit Singh", "Befikre", 2016, "Happy", ["happy", "party", "romantic"]),
    ("Matargashti", "Mohit Chauhan", "Tamasha", 2015, "Happy", ["happy", "energetic"]),

    # ---------------- Party / Dance ----------------
    ("Kar Gayi Chull", "Badshah, Neha Kakkar, Fazilpuria", "Kapoor & Sons", 2016, "Party", ["party", "dance", "energetic"]),
    ("Abhi Toh Party Shuru Hui Hai", "Badshah, Aastha Gill", "Khoobsurat", 2014, "Party", ["party", "dance", "energetic"]),
    ("London Thumakda", "Labh Janjua, Sonu Kakkar, Neha Kakkar", "Queen", 2013, "Party", ["party", "dance", "happy"]),
    ("Desi Girl", "Vishal Dadlani, Sunidhi Chauhan", "Dostana", 2008, "Party", ["party", "dance"]),
    ("Balam Pichkari", "Vishal Dadlani, Shalmali Kholgade", "Yeh Jawaani Hai Deewani", 2013, "Party", ["party", "dance", "happy"]),
    ("Aankh Marey", "Neha Kakkar, Mika Singh", "Simmba", 2018, "Party", ["party", "dance"]),
    ("Saturday Saturday", "Indeep Bakshi, Badshah", "Humpty Sharma Ki Dulhania", 2014, "Party", ["party", "dance"]),
    ("Malhari", "Vishal Dadlani", "Bajirao Mastani", 2015, "Party", ["energetic", "dance", "party"]),

    # ---------------- Energetic / Motivational / Workout ----------------
    ("Zinda", "Siddharth Mahadevan", "Bhaag Milkha Bhaag", 2013, "Motivational", ["motivational", "energetic"]),
    ("Sultan", "Sukhwinder Singh, Shadab Faridi", "Sultan", 2016, "Motivational", ["motivational", "energetic"]),
    ("Brothers Anthem", "Vishal Dadlani", "Brothers", 2015, "Motivational", ["motivational", "energetic"]),
    ("Dhaakad", "Raftaar", "Dangal", 2016, "Motivational", ["motivational", "energetic"]),
    ("Kar Har Maidaan Fateh", "Sukhwinder Singh, Shreya Ghoshal", "Sanju", 2018, "Motivational", ["motivational", "energetic"]),
    ("Apna Time Aayega", "Ranveer Singh, DIVINE", "Gully Boy", 2019, "Motivational", ["motivational", "energetic", "angry"]),
    ("Bhaag Milkha Bhaag", "Siddharth Mahadevan, Divya Kumar", "Bhaag Milkha Bhaag", 2013, "Motivational", ["motivational", "energetic"]),
    ("Give Me Some Sunshine", "Suraj Jagan, Sharman Joshi", "3 Idiots", 2009, "Motivational", ["sad", "motivational", "calm"]),

    # ---------------- Calm / Peaceful ----------------
    ("Kun Faya Kun", "A. R. Rahman, Javed Ali, Mohit Chauhan", "Rockstar", 2011, "Sufi", ["calm", "devotional", "sufi"]),
    ("Iktara", "Kavita Seth, Amitabh Bhattacharya", "Wake Up Sid", 2009, "Calm", ["calm", "happy", "nostalgic"]),
    ("Phir Se Ud Chala", "Mohit Chauhan", "Rockstar", 2011, "Calm", ["calm", "motivational", "nostalgic"]),
    ("Tum Ho", "Mohit Chauhan, Suzanne D'Mello", "Rockstar", 2011, "Calm", ["calm", "romantic", "sad"]),
    ("Naina", "Sona Mohapatra", "Khoobsurat", 2014, "Calm", ["calm", "romantic"]),
    ("Luka Chuppi", "Lata Mangeshkar, A. R. Rahman", "Rang De Basanti", 2006, "Calm", ["sad", "calm", "nostalgic"]),
    ("Tere Bina", "A. R. Rahman, Chinmayi", "Guru", 2007, "Sufi", ["calm", "romantic", "sufi"]),
    ("Ae Zindagi Gale Laga Le", "Arijit Singh", "Dear Zindagi", 2016, "Calm", ["calm", "motivational", "nostalgic"]),

    # ---------------- Nostalgic / Old classics / 90s ----------------
    ("Lag Ja Gale", "Lata Mangeshkar", "Woh Kaun Thi", 1964, "Old Classic", ["nostalgic", "sad", "romantic", "calm"]),
    ("Kabhi Kabhie Mere Dil Mein", "Mukesh", "Kabhi Kabhie", 1976, "Old Classic", ["nostalgic", "romantic", "calm"]),
    ("Pal Pal Dil Ke Paas", "Kishore Kumar", "Blackmail", 1973, "Old Classic", ["nostalgic", "romantic"]),
    ("Chura Liya Hai Tumne", "Asha Bhosle, Mohammed Rafi", "Yaadon Ki Baaraat", 1973, "Old Classic", ["nostalgic", "romantic", "happy"]),
    ("Mere Sapno Ki Rani", "Kishore Kumar", "Aradhana", 1969, "Old Classic", ["nostalgic", "happy", "romantic"]),
    ("Yeh Dosti", "Kishore Kumar, Manna Dey", "Sholay", 1975, "Old Classic", ["nostalgic", "happy"]),
    ("Ek Ladki Ko Dekha", "Kumar Sanu", "1942: A Love Story", 1994, "90s", ["nostalgic", "romantic", "calm"]),
    ("Kuch Na Kaho", "Kumar Sanu", "1942: A Love Story", 1994, "90s", ["nostalgic", "romantic"]),
    ("Tum Se Milke", "Suresh Wadkar", "Parinda", 1989, "90s", ["nostalgic", "romantic"]),
    ("Dil Chahta Hai", "Shankar Mahadevan", "Dil Chahta Hai", 2001, "2000s", ["happy", "nostalgic", "motivational"]),
    ("Kal Ho Naa Ho", "Sonu Nigam", "Kal Ho Naa Ho", 2003, "2000s", ["sad", "nostalgic", "motivational"]),
    ("Aaoge Jab Tum", "Ustad Rashid Khan", "Jab We Met", 2007, "2000s", ["calm", "romantic", "nostalgic"]),

    # ---------------- Devotional ----------------
    ("Ae Maalik Tere Bande Hum", "Lata Mangeshkar", "Do Aankhen Barah Haath", 1957, "Devotional", ["devotional", "calm", "motivational"]),
    ("Achyutam Keshavam", "Vishal Bhardwaj", "Bhajan", 2013, "Devotional", ["devotional", "calm"]),
    ("Hanuman Chalisa", "Hariharan", "Shree Hanuman Chalisa", 2000, "Devotional", ["devotional", "calm", "motivational"]),
    ("Raghupati Raghav Raja Ram", "Lata Mangeshkar", "Bhajan", 1970, "Devotional", ["devotional", "calm", "patriotic"]),
    ("Vaishnav Jan To", "Lata Mangeshkar", "Bhajan", 1970, "Devotional", ["devotional", "calm"]),

    # ---------------- Sufi ----------------
    ("Bulleya", "Amit Mishra, Shilpa Rao", "Ae Dil Hai Mushkil", 2016, "Sufi", ["sufi", "romantic", "energetic"]),
    ("Arziyan", "Javed Ali, Kailash Kher", "Delhi-6", 2009, "Sufi", ["sufi", "devotional", "calm"]),
    ("Khwaja Mere Khwaja", "A. R. Rahman", "Jodhaa Akbar", 2008, "Sufi", ["sufi", "devotional", "calm"]),
    ("Piya Haji Ali", "A. R. Rahman, Srinivas", "Fiza", 2000, "Sufi", ["sufi", "devotional"]),
    ("Kabhi Jo Baadal Barse", "Arijit Singh", "Jackpot", 2013, "Sufi", ["sad", "romantic", "calm"]),

    # ---------------- Folk ----------------
    ("Nimbooda", "Kavita Krishnamurthy", "Hum Dil De Chuke Sanam", 1999, "Folk", ["folk", "dance", "happy"]),
    ("Chaudhary", "Mame Khan, Amit Trivedi", "Coke Studio India", 2015, "Folk", ["folk", "energetic", "happy"]),
    ("Ghoomar", "Shreya Ghoshal, Swaroop Khan", "Padmaavat", 2018, "Folk", ["folk", "dance", "happy"]),
    ("Genda Phool", "Rekha Bhardwaj, Shraddha Pandit", "Delhi-6", 2009, "Folk", ["folk", "happy", "dance"]),

    # ---------------- Patriotic ----------------
    ("Maa Tujhe Salaam", "A. R. Rahman", "Vande Mataram", 1997, "Patriotic", ["patriotic", "motivational", "energetic"]),
    ("Ae Watan", "Arijit Singh", "Raazi", 2018, "Patriotic", ["patriotic", "calm", "sad"]),
    ("Teri Mitti", "B Praak", "Kesari", 2019, "Patriotic", ["patriotic", "sad", "motivational"]),
    ("Rang De Basanti", "Daler Mehndi, Chitra", "Rang De Basanti", 2006, "Patriotic", ["patriotic", "energetic", "motivational"]),
    ("Sandese Aate Hain", "Sonu Nigam, Roop Kumar Rathod", "Border", 1997, "Patriotic", ["patriotic", "sad", "nostalgic"]),

    # ---------------- Indie Hindi ----------------
    ("Choo Lo", "The Local Train", "Aalas Ka Pedh", 2015, "Indie", ["indie", "romantic", "calm"]),
    ("Khudi", "The Local Train", "Vaaqif", 2018, "Indie", ["indie", "motivational", "energetic"]),
    ("Kho Gaye Hum Kahan", "Jasleen Royal, Prateek Kuhad", "Baar Baar Dekho", 2016, "Indie", ["indie", "calm", "nostalgic"]),
    ("Kasoor", "Prateek Kuhad", "Kasoor", 2021, "Indie", ["indie", "sad", "romantic", "calm"]),
    ("Baarishein", "Anuv Jain", "Baarishein", 2019, "Indie", ["indie", "calm", "romantic"]),
    ("Dil Beparvah", "Ankur Tewari", "Kya Dilli Kya Lahore", 2014, "Indie", ["indie", "calm", "motivational"]),
    ("Riha", "Shirley Setia, Anurag Saikia", "Riha", 2020, "Indie", ["indie", "calm", "romantic"]),
]
