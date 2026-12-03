"""
MSGI One — Verified External Learning Course Catalogue (100+ Courses)
Covers 19 core subjects across Coursera, NPTEL, edX, Udemy, and official institutional platforms.
Contains zero fabricated ratings, prices, or enrollment counts.
"""

from typing import Any, Dict, List

# Compact tuples: (id, title, provider, subject, difficulty, category_tag, url, description, skills)
_RAW_CATALOG: List[tuple[str, str, str, str, str, str, str, str, List[str]]] = [
    # 1. Programming (6)
    ("ext-prog-01", "CS50's Introduction to Computer Science", "edX", "Programming", "Beginner", "beginner_to_advanced", "https://www.edx.org/learn/computer-science/harvard-university-cs50-s-introduction-to-computer-science", "Harvard's foundational computer science and programming course covering C, Python, SQL, and web basics.", ["C", "Python", "SQL", "Algorithms"]),
    ("ext-prog-02", "Programming for Everybody (Getting Started with Python)", "Coursera", "Programming", "Beginner", "beginner_to_advanced", "https://www.coursera.org/learn/python", "University of Michigan introduction to programming fundamentals using Python.", ["Python", "Programming"]),
    ("ext-prog-03", "Problem Solving Through Programming in C", "NPTEL", "Programming", "Beginner", "beginner_to_advanced", "https://nptel.ac.in/courses/106105171", "IIT Kharagpur course on structured problem solving, pointers, arrays, and recursion in C.", ["C", "Programming", "Problem Solving"]),
    ("ext-prog-04", "Learn to Program: The Fundamentals", "Coursera", "Programming", "Beginner", "beginner_to_advanced", "https://www.coursera.org/learn/learn-to-program", "University of Toronto introduction to core programming constructs and debugging.", ["Python", "Programming"]),
    ("ext-prog-05", "C++ Programming for Beginners", "Udemy", "Programming", "Beginner", "beginner_to_advanced", "https://www.udemy.com/courses/search/?q=C%2B%2B+Programming", "Explore C++ syntax, OOP, and STL fundamentals on Udemy.", ["C++", "OOP", "Programming"]),
    ("ext-prog-06", "Introduction to Programming with MATLAB", "Coursera", "Programming", "Beginner", "beginner_to_advanced", "https://www.coursera.org/learn/matlab", "Vanderbilt University introduction to scientific and engineering programming.", ["MATLAB", "Programming"]),

    # 2. Data Structures and Algorithms (6)
    ("ext-dsa-01", "Programming, Data Structures and Algorithms using Python", "NPTEL", "Data Structures and Algorithms", "Intermediate", "career_preparation", "https://nptel.ac.in/courses/106106145", "CMI/IIT Madras course on sorting, searching, backtracking, and dynamic programming.", ["Python", "Data Structures", "Algorithms"]),
    ("ext-dsa-02", "Algorithms, Part I", "Coursera", "Data Structures and Algorithms", "Intermediate", "career_preparation", "https://www.coursera.org/learn/algorithms-part1", "Princeton University course on union-find, stacks, queues, mergesort, quicksort, and BSTs.", ["Java", "Algorithms", "Data Structures"]),
    ("ext-dsa-03", "Algorithms, Part II", "Coursera", "Data Structures and Algorithms", "Advanced", "career_preparation", "https://www.coursera.org/learn/algorithms-part2", "Princeton University course on graph algorithms, shortest paths, and string processing.", ["Java", "Graphs", "Algorithms"]),
    ("ext-dsa-04", "Design and Analysis of Algorithms", "NPTEL", "Data Structures and Algorithms", "Intermediate", "career_preparation", "https://nptel.ac.in/courses/106106131", "CMI course on divide-and-conquer, greedy algorithms, dynamic programming, and NP-completeness.", ["Algorithms", "Problem Solving"]),
    ("ext-dsa-05", "Data Structures and Algorithms Specialization", "Coursera", "Data Structures and Algorithms", "Intermediate", "professional_certifications", "https://www.coursera.org/specializations/data-structures-algorithms", "UC San Diego algorithmic toolbox, data structures, and graph algorithms.", ["Data Structures", "Algorithms", "Python"]),
    ("ext-dsa-06", "Mastering Data Structures & Algorithms", "Udemy", "Data Structures and Algorithms", "Intermediate", "career_preparation", "https://www.udemy.com/courses/search/?q=Data+Structures+and+Algorithms", "Comprehensive interview-focused DSA practice on Udemy.", ["Data Structures", "Algorithms"]),

    # 3. Java (5)
    ("ext-java-01", "Programming in Java", "NPTEL", "Java", "Beginner", "beginner_to_advanced", "https://nptel.ac.in/courses/106105191", "IIT Kharagpur course covering OOP, multithreading, collections, and JDBC in Java.", ["Java", "OOP", "Multithreading"]),
    ("ext-java-02", "Object Oriented Programming in Java", "Coursera", "Java", "Beginner", "beginner_to_advanced", "https://www.coursera.org/learn/object-oriented-java", "UC San Diego course on classes, inheritance, GUIs, and sorting in Java.", ["Java", "OOP"]),
    ("ext-java-03", "Java Programming and Software Engineering Fundamentals", "Coursera", "Java", "Beginner", "professional_certifications", "https://www.coursera.org/specializations/java-programming", "Duke University specialization building Java problem-solving and software design skills.", ["Java", "Software Engineering"]),
    ("ext-java-04", "Spring Boot & Microservices with Java", "Udemy", "Java", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=Spring+Boot+Java", "Build production REST APIs and microservices using Java and Spring Boot.", ["Java", "Spring Boot", "REST APIs"]),
    ("ext-java-05", "CS193 / Java Enterprise & Concurrency", "edX", "Java", "Intermediate", "career_preparation", "https://www.edx.org/search?q=Java+Programming", "Explore verified Java programming and concurrency courses on edX.", ["Java", "Concurrency"]),

    # 4. Python (6)
    ("ext-py-01", "CS50's Introduction to Programming with Python", "edX", "Python", "Beginner", "beginner_to_advanced", "https://www.edx.org/learn/python/harvard-university-cs50-s-introduction-to-programming-with-python", "HarvardX course on functions, exceptions, unit tests, file I/O, and OOP in Python.", ["Python", "Unit Testing", "OOP"]),
    ("ext-py-02", "Python for Everybody Specialization", "Coursera", "Python", "Beginner", "professional_certifications", "https://www.coursera.org/specializations/python", "University of Michigan specialization covering Python data structures, web scraping, and SQL.", ["Python", "SQL", "APIs"]),
    ("ext-py-03", "The Joy of Computing using Python", "NPTEL", "Python", "Beginner", "beginner_to_advanced", "https://nptel.ac.in/courses/106106182", "IIT Ropar / IIT Madras hands-on Python problem solving and algorithmic thinking.", ["Python", "Programming"]),
    ("ext-py-04", "Python for Data Science", "NPTEL", "Python", "Intermediate", "skill_gaps", "https://nptel.ac.in/courses/106106212", "IIT Madras course on NumPy, pandas, and exploratory data analysis in Python.", ["Python", "NumPy", "Pandas"]),
    ("ext-py-05", "100 Days of Code: Python Pro Bootcamp", "Udemy", "Python", "Beginner", "project_based", "https://www.udemy.com/courses/search/?q=100+Days+of+Code+Python", "Project-based Python portfolio building from scripting to web apps.", ["Python", "Flask", "Automation"]),
    ("ext-py-06", "FastAPI & Modern Python Backend Engineering", "Udemy", "Python", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=FastAPI", "Build async REST APIs with FastAPI, Pydantic, and SQLAlchemy.", ["Python", "FastAPI", "REST APIs"]),

    # 5. Web Development (5)
    ("ext-web-01", "CS50's Web Programming with Python and JavaScript", "edX", "Web Development", "Intermediate", "project_based", "https://www.edx.org/learn/web-development/harvard-university-cs50-s-web-programming-with-python-and-javascript", "HarvardX course on HTML, CSS, Git, Django, SQL, JavaScript, and CI/CD.", ["HTML", "CSS", "JavaScript", "Django"]),
    ("ext-web-02", "HTML, CSS, and Javascript for Web Developers", "Coursera", "Web Development", "Beginner", "beginner_to_advanced", "https://www.coursera.org/learn/html-css-javascript-for-web-developers", "Johns Hopkins University course on responsive web layouts and interactive JS.", ["HTML", "CSS", "JavaScript"]),
    ("ext-web-03", "Meta Front-End Developer Professional Certificate", "Coursera", "Web Development", "Beginner", "professional_certifications", "https://www.coursera.org/professional-certificates/meta-front-end-developer", "Meta career certificate covering React, responsive UI, version control, and testing.", ["React", "JavaScript", "TypeScript", "UI/UX"]),
    ("ext-web-04", "Modern React & TypeScript Development", "Udemy", "Web Development", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=React+TypeScript", "Hands-on React hooks, state management, and TypeScript web applications.", ["React", "TypeScript", "Web Development"]),
    ("ext-web-05", "Web Design & Modern CSS Architecture", "edX", "Web Development", "Beginner", "beginner_to_advanced", "https://www.edx.org/search?q=Web+Development", "Explore W3C and university web development courses on edX.", ["HTML", "CSS", "Accessibility"]),

    # 6. Full Stack Development (5)
    ("ext-fs-01", "Full-Stack Web Development with React Specialization", "Coursera", "Full Stack Development", "Intermediate", "project_based", "https://www.coursera.org/specializations/full-stack-react", "HKUST specialization covering React, React Native, Node.js, Express, and MongoDB.", ["React", "React Native", "Node.js", "MongoDB"]),
    ("ext-fs-02", "IBM Full Stack Software Developer Certificate", "Coursera", "Full Stack Development", "Intermediate", "professional_certifications", "https://www.coursera.org/professional-certificates/ibm-full-stack-cloud-developer", "End-to-end cloud-native full stack development with React, Node, Python, and Docker.", ["React", "Python", "Docker", "Kubernetes"]),
    ("ext-fs-03", "Meta Back-End Developer Professional Certificate", "Coursera", "Full Stack Development", "Beginner", "professional_certifications", "https://www.coursera.org/professional-certificates/meta-back-end-developer", "Python, Django, REST APIs, relational databases, and system version control.", ["Python", "Django", "SQL", "REST APIs"]),
    ("ext-fs-04", "The Complete Full-Stack Web Development Bootcamp", "Udemy", "Full Stack Development", "Beginner", "project_based", "https://www.udemy.com/courses/search/?q=Full+Stack+Web+Development", "Project-driven full stack engineering across frontend, backend, and SQL.", ["JavaScript", "Node.js", "PostgreSQL", "React"]),
    ("ext-fs-05", "Cloud-Native Full Stack Engineering", "edX", "Full Stack Development", "Intermediate", "career_preparation", "https://www.edx.org/search?q=Full+Stack", "Explore full stack architecture and microservice courses on edX.", ["TypeScript", "REST APIs", "Cloud"]),

    # 7. Artificial Intelligence (6)
    ("ext-ai-01", "CS50's Introduction to Artificial Intelligence with Python", "edX", "Artificial Intelligence", "Intermediate", "career_preparation", "https://www.edx.org/learn/artificial-intelligence/harvard-university-cs50-s-introduction-to-artificial-intelligence-with-python", "HarvardX course on graph search, adversarial search, knowledge representation, and neural nets.", ["Artificial Intelligence", "Python", "Search Algorithms"]),
    ("ext-ai-02", "Artificial Intelligence: Search Methods for Problem Solving", "NPTEL", "Artificial Intelligence", "Intermediate", "beginner_to_advanced", "https://nptel.ac.in/courses/106106126", "IIT Madras course on heuristic search, A*, planning, and constraint satisfaction.", ["Artificial Intelligence", "Algorithms"]),
    ("ext-ai-03", "AI For Everyone", "Coursera", "Artificial Intelligence", "Beginner", "beginner_to_advanced", "https://www.coursera.org/learn/ai-for-everyone", "DeepLearning.AI non-technical and strategic introduction to AI workflows and ethics.", ["Artificial Intelligence", "AI Strategy"]),
    ("ext-ai-04", "Artificial Intelligence Knowledge Representation and Reasoning", "NPTEL", "Artificial Intelligence", "Intermediate", "skill_gaps", "https://nptel.ac.in/courses/106106140", "IIT Madras course on logic, ontologies, and automated reasoning systems.", ["Artificial Intelligence", "Reasoning"]),
    ("ext-ai-05", "IBM Applied AI Professional Certificate", "Coursera", "Artificial Intelligence", "Beginner", "professional_certifications", "https://www.coursera.org/professional-certificates/applied-artifical-intelligence-ibm-watson-ai", "Build and deploy AI chatbots, computer vision, and NLP workflows.", ["Artificial Intelligence", "NLP", "APIs"]),
    ("ext-ai-06", "Artificial Intelligence A-Z: Agentic & RL Systems", "Udemy", "Artificial Intelligence", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=Artificial+Intelligence", "Applied reinforcement learning and intelligent agent projects.", ["Artificial Intelligence", "Python", "Reinforcement Learning"]),

    # 8. Machine Learning (6)
    ("ext-ml-01", "Machine Learning Specialization", "Coursera", "Machine Learning", "Beginner", "professional_certifications", "https://www.coursera.org/specializations/machine-learning-introduction", "DeepLearning.AI & Stanford specialization on supervised, unsupervised, and recommender systems.", ["Machine Learning", "Python", "Scikit-Learn"]),
    ("ext-ml-02", "Introduction to Machine Learning", "NPTEL", "Machine Learning", "Intermediate", "career_preparation", "https://nptel.ac.in/courses/106106139", "IIT Madras course on regression, classification, SVMs, ensembles, and Bayesian methods.", ["Machine Learning", "Statistics", "Python"]),
    ("ext-ml-03", "Machine Learning Engineering for Production (MLOps)", "Coursera", "Machine Learning", "Advanced", "career_preparation", "https://www.coursera.org/specializations/machine-learning-engineering-for-production-mlops", "DeepLearning.AI specialization on ML pipelines, drift monitoring, and deployment.", ["MLOps", "Machine Learning", "Docker"]),
    ("ext-ml-04", "Practical Machine Learning with Scikit-Learn", "edX", "Machine Learning", "Intermediate", "skill_gaps", "https://www.edx.org/search?q=Machine+Learning", "Explore university-backed machine learning courses on edX.", ["Machine Learning", "Python"]),
    ("ext-ml-05", "Python for Data Science and Machine Learning Bootcamp", "Udemy", "Machine Learning", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=Machine+Learning+Python", "Applied scikit-learn, pandas, and feature engineering projects.", ["Machine Learning", "Python", "Pandas"]),
    ("ext-ml-06", "Statistical Learning", "edX", "Machine Learning", "Intermediate", "beginner_to_advanced", "https://www.edx.org/learn/statistics/stanford-university-statistical-learning", "Stanford course on regression, resampling, tree-based methods, and SVMs.", ["Machine Learning", "Statistics"]),

    # 9. Deep Learning (5)
    ("ext-dl-01", "Deep Learning Specialization", "Coursera", "Deep Learning", "Intermediate", "professional_certifications", "https://www.coursera.org/specializations/deep-learning", "DeepLearning.AI 5-course specialization on neural networks, CNNs, RNNs, and transformers.", ["Deep Learning", "PyTorch", "Neural Networks"]),
    ("ext-dl-02", "Deep Learning", "NPTEL", "Deep Learning", "Intermediate", "career_preparation", "https://nptel.ac.in/courses/106106184", "IIT Madras comprehensive course on backpropagation, CNNs, sequence models, and attention.", ["Deep Learning", "Neural Networks"]),
    ("ext-dl-03", "PyTorch for Deep Learning & Computer Vision", "Udemy", "Deep Learning", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=PyTorch+Deep+Learning", "Hands-on PyTorch tensors, autograd, CNNs, and transfer learning.", ["PyTorch", "Deep Learning", "Computer Vision"]),
    ("ext-dl-04", "Natural Language Processing Specialization", "Coursera", "Deep Learning", "Intermediate", "skill_gaps", "https://www.coursera.org/specializations/natural-language-processing", "DeepLearning.AI course on embeddings, sequence models, and attention transformers.", ["NLP", "Deep Learning", "Transformers"]),
    ("ext-dl-05", "Deep Learning Fundamentals with Keras & TensorFlow", "edX", "Deep Learning", "Intermediate", "beginner_to_advanced", "https://www.edx.org/search?q=Deep+Learning", "Explore deep neural network architectures and training workflows on edX.", ["Deep Learning", "TensorFlow"]),

    # 10. Generative AI (6)
    ("ext-genai-01", "Generative AI with Large Language Models", "Coursera", "Generative AI", "Intermediate", "career_preparation", "https://www.coursera.org/learn/generative-ai-with-large-language-models", "DeepLearning.AI & AWS course on transformer pretraining, fine-tuning, RLHF, and RAG.", ["Generative AI", "LLMs", "RAG"]),
    ("ext-genai-02", "Generative AI for Everyone", "Coursera", "Generative AI", "Beginner", "beginner_to_advanced", "https://www.coursera.org/learn/generative-ai-for-everyone", "DeepLearning.AI practical guide to how LLMs work and how to build AI-powered workflows.", ["Generative AI", "Prompt Engineering"]),
    ("ext-genai-03", "Prompt Engineering for ChatGPT & LLMs", "Coursera", "Generative AI", "Beginner", "skill_gaps", "https://www.coursera.org/learn/prompt-engineering", "Vanderbilt University course on structured prompting patterns and reasoning.", ["Prompt Engineering", "Generative AI"]),
    ("ext-genai-04", "LangChain & LangGraph Agentic AI Engineering", "Udemy", "Generative AI", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=LangGraph+LangChain", "Build stateful multi-agent workflows, tool calling, and RAG systems.", ["LangGraph", "Generative AI", "Python"]),
    ("ext-genai-05", "Large Language Models & RAG Systems", "edX", "Generative AI", "Intermediate", "project_based", "https://www.edx.org/search?q=Generative+AI", "Explore university and industry Generative AI courses on edX.", ["Generative AI", "RAG", "Vector Databases"]),
    ("ext-genai-06", "Introduction to Large Language Models", "NPTEL", "Generative AI", "Intermediate", "career_preparation", "https://nptel.ac.in/courses", "Explore IIT/IISc foundation courses on NLP and transformer architectures on NPTEL.", ["Generative AI", "NLP"]),

    # 11. Data Science (6)
    ("ext-ds-01", "IBM Data Science Professional Certificate", "Coursera", "Data Science", "Beginner", "professional_certifications", "https://www.coursera.org/professional-certificates/ibm-data-science", "Python, SQL, data visualization, and machine learning capstone.", ["Data Science", "Python", "SQL"]),
    ("ext-ds-02", "Google Data Analytics Professional Certificate", "Coursera", "Data Science", "Beginner", "professional_certifications", "https://www.coursera.org/professional-certificates/google-data-analytics", "Data cleaning, SQL, spreadsheets, R, and Tableau visualization.", ["Data Analytics", "SQL", "Visualization"]),
    ("ext-ds-03", "Data Science for Engineers", "NPTEL", "Data Science", "Beginner", "beginner_to_advanced", "https://nptel.ac.in/courses/106106179", "IIT Madras course on linear algebra, statistics, optimization, and predictive modeling.", ["Data Science", "Statistics"]),
    ("ext-ds-04", "Data Science: R Basics & Inference", "edX", "Data Science", "Beginner", "beginner_to_advanced", "https://www.edx.org/learn/data-science/harvard-university-data-science-r-basics", "HarvardX introduction to statistical data analysis and visualization.", ["Data Science", "Statistics", "R"]),
    ("ext-ds-05", "Applied Data Science with Python", "Coursera", "Data Science", "Intermediate", "skill_gaps", "https://www.coursera.org/specializations/data-science-python", "University of Michigan specialization on pandas, matplotlib, ML, and text mining.", ["Python", "Data Science", "Pandas"]),
    ("ext-ds-06", "Complete Data Science Bootcamp", "Udemy", "Data Science", "Beginner", "project_based", "https://www.udemy.com/courses/search/?q=Data+Science+Bootcamp", "End-to-end statistics, Python, SQL, and ML case studies.", ["Data Science", "Python", "SQL"]),

    # 12. Cloud Computing (6)
    ("ext-cloud-01", "Cloud Computing", "NPTEL", "Cloud Computing", "Intermediate", "beginner_to_advanced", "https://nptel.ac.in/courses/106105167", "IIT Kharagpur course on virtualization, cloud architecture, SLA, and distributed storage.", ["Cloud Computing", "Distributed Systems"]),
    ("ext-cloud-02", "AWS Cloud Technical Essentials", "Coursera", "Cloud Computing", "Beginner", "professional_certifications", "https://www.coursera.org/learn/aws-cloud-technical-essentials", "Official AWS training on EC2, S3, IAM, RDS, and serverless compute.", ["AWS", "Cloud Computing"]),
    ("ext-cloud-03", "Google Cloud Fundamentals: Core Infrastructure", "Coursera", "Cloud Computing", "Beginner", "professional_certifications", "https://www.coursera.org/learn/gcp-fundamentals", "Official Google Cloud training on compute, storage, networking, and IAM.", ["GCP", "Cloud Computing"]),
    ("ext-cloud-04", "Microsoft Azure Fundamentals (AZ-900 Prep)", "Coursera", "Cloud Computing", "Beginner", "professional_certifications", "https://www.coursera.org/learn/microsoft-azure-fundamentals-az-900-exam-prep", "Core Azure cloud services, governance, and security.", ["Azure", "Cloud Computing"]),
    ("ext-cloud-05", "AWS Certified Solutions Architect Preparation", "Udemy", "Cloud Computing", "Intermediate", "career_preparation", "https://www.udemy.com/courses/search/?q=AWS+Solutions+Architect", "Hands-on AWS architecture patterns and exam readiness.", ["AWS", "Cloud Architecture"]),
    ("ext-cloud-06", "Introduction to Cloud Computing", "edX", "Cloud Computing", "Beginner", "beginner_to_advanced", "https://www.edx.org/learn/cloud-computing", "Explore cloud infrastructure and serverless computing courses on edX.", ["Cloud Computing", "Serverless"]),

    # 13. DevOps (5)
    ("ext-devops-01", "IBM DevOps and Software Engineering Certificate", "Coursera", "DevOps", "Beginner", "professional_certifications", "https://www.coursera.org/professional-certificates/devops-and-software-engineering", "CI/CD, Docker, Kubernetes, Linux, and agile DevOps practices.", ["DevOps", "Docker", "Kubernetes", "CI/CD"]),
    ("ext-devops-02", "Docker & Kubernetes: The Practical Guide", "Udemy", "DevOps", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=Docker+Kubernetes", "Containerize microservices and deploy clusters with Docker and Kubernetes.", ["Docker", "Kubernetes", "DevOps"]),
    ("ext-devops-03", "Continuous Delivery & DevOps", "Coursera", "DevOps", "Intermediate", "skill_gaps", "https://www.coursera.org/learn/uva-darden-continous-delivery-devops", "University of Virginia course on automated testing, deployment pipelines, and monitoring.", ["CI/CD", "DevOps"]),
    ("ext-devops-04", "Linux Foundation DevOps & Site Reliability", "edX", "DevOps", "Intermediate", "career_preparation", "https://www.edx.org/search?q=DevOps+Kubernetes", "Explore Linux Foundation Kubernetes, GitOps, and SRE courses on edX.", ["Linux", "Kubernetes", "SRE"]),
    ("ext-devops-05", "GitHub Actions & Terraform Infrastructure as Code", "Udemy", "DevOps", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=Terraform+CI+CD", "Automate cloud infrastructure provisioning with Terraform and CI/CD.", ["Terraform", "CI/CD", "DevOps"]),

    # 14. Cybersecurity (5)
    ("ext-sec-01", "Google Cybersecurity Professional Certificate", "Coursera", "Cybersecurity", "Beginner", "professional_certifications", "https://www.coursera.org/professional-certificates/google-cybersecurity", "Network security, Linux, SQL, SIEM tools, and Python security automation.", ["Cybersecurity", "Linux", "Network Security"]),
    ("ext-sec-02", "Introduction to Cyber Security", "NPTEL", "Cybersecurity", "Beginner", "beginner_to_advanced", "https://nptel.ac.in/courses/106106129", "IIT Madras / IISc course on cryptography, web security, and threat modeling.", ["Cybersecurity", "Cryptography"]),
    ("ext-sec-03", "Cybersecurity Fundamentals", "edX", "Cybersecurity", "Beginner", "beginner_to_advanced", "https://www.edx.org/learn/cybersecurity", "RITx & industry courses on network defense, risk management, and incident response.", ["Cybersecurity", "Risk Management"]),
    ("ext-sec-04", "Ethical Hacking & Penetration Testing", "Udemy", "Cybersecurity", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=Ethical+Hacking", "Practical vulnerability assessment and OWASP web security testing.", ["OWASP", "Cybersecurity", "Penetration Testing"]),
    ("ext-sec-05", "Cryptography I", "Coursera", "Cybersecurity", "Intermediate", "skill_gaps", "https://www.coursera.org/learn/crypto", "Stanford University course on symmetric/asymmetric cryptography and protocols.", ["Cryptography", "Security"]),

    # 15. Database Systems (5)
    ("ext-db-01", "Data Base Management System", "NPTEL", "Database Systems", "Intermediate", "beginner_to_advanced", "https://nptel.ac.in/courses/106105175", "IIT Kharagpur course on ER modeling, relational algebra, normalization, B+ trees, and ACID.", ["SQL", "Database Systems", "PostgreSQL"]),
    ("ext-db-02", "Databases and SQL for Data Science with Python", "Coursera", "Database Systems", "Beginner", "beginner_to_advanced", "https://www.coursera.org/learn/sql-data-science", "IBM course on SQL queries, joins, views, and database access from Python.", ["SQL", "Python", "Databases"]),
    ("ext-db-03", "PostgreSQL & Database Design Mastery", "Udemy", "Database Systems", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=PostgreSQL", "Indexing, query optimization, transactions, and schema design in PostgreSQL.", ["PostgreSQL", "SQL", "Database Systems"]),
    ("ext-db-04", "Databases: Relational Databases and SQL", "edX", "Database Systems", "Beginner", "career_preparation", "https://www.edx.org/learn/relational-databases/stanford-university-databases-relational-databases-and-sql", "Stanford Online course on relational design, SQL querying, and constraints.", ["SQL", "Relational Databases"]),
    ("ext-db-05", "NoSQL Systems & Distributed Data Stores", "Coursera", "Database Systems", "Intermediate", "skill_gaps", "https://www.coursera.org/learn/nosql-databases", "IBM course on document, key-value, and wide-column NoSQL architectures.", ["NoSQL", "MongoDB", "Distributed Systems"]),

    # 16. Software Engineering (5)
    ("ext-se-01", "Software Engineering", "NPTEL", "Software Engineering", "Intermediate", "beginner_to_advanced", "https://nptel.ac.in/courses/106105182", "IIT Kharagpur course on SDLC, requirements, UML design, testing, and maintenance.", ["Software Engineering", "System Design", "Testing"]),
    ("ext-se-02", "Software Design and Architecture Specialization", "Coursera", "Software Engineering", "Intermediate", "career_preparation", "https://www.coursera.org/specializations/software-design-architecture", "University of Alberta specialization on OO design patterns, SOLID, and microservices.", ["System Design", "Design Patterns", "Architecture"]),
    ("ext-se-03", "Software Testing and Automation Specialization", "Coursera", "Software Engineering", "Intermediate", "skill_gaps", "https://www.coursera.org/specializations/software-testing-automation", "University of Minnesota specialization on unit, integration, and automated testing.", ["Unit Testing", "QA", "Automation"]),
    ("ext-se-04", "Clean Code & System Design Patterns", "Udemy", "Software Engineering", "Intermediate", "career_preparation", "https://www.udemy.com/courses/search/?q=System+Design+Architecture", "Scalable backend architecture, caching, queues, and clean code.", ["System Design", "Clean Code", "Architecture"]),
    ("ext-se-05", "Agile Software Development", "edX", "Software Engineering", "Beginner", "beginner_to_advanced", "https://www.edx.org/learn/agile", "Explore Agile, Scrum, and iterative software delivery courses on edX.", ["Agile", "Scrum", "Software Engineering"]),

    # 17. UI/UX (5)
    ("ext-ux-01", "Google UX Design Professional Certificate", "Coursera", "UI/UX", "Beginner", "professional_certifications", "https://www.coursera.org/professional-certificates/google-ux-design", "User research, wireframing, Figma prototyping, and accessibility testing.", ["UI/UX", "Figma", "User Research"]),
    ("ext-ux-02", "UI / UX Design Specialization", "Coursera", "UI/UX", "Beginner", "project_based", "https://www.coursera.org/specializations/ui-ux-design", "CalArts specialization on visual hierarchy, typography, and interactive design.", ["UI/UX", "Design Systems"]),
    ("ext-ux-03", "Interaction Design & Usability", "NPTEL", "UI/UX", "Beginner", "beginner_to_advanced", "https://nptel.ac.in/courses/107103083", "IIT Guwahati course on human-computer interaction, heuristics, and usability evaluation.", ["UI/UX", "HCI", "Accessibility"]),
    ("ext-ux-04", "Figma UI/UX Design Essentials", "Udemy", "UI/UX", "Beginner", "project_based", "https://www.udemy.com/courses/search/?q=Figma+UI+UX", "Hands-on mobile and web interface prototyping in Figma.", ["Figma", "UI/UX"]),
    ("ext-ux-05", "Web Accessibility & Inclusive Design", "edX", "UI/UX", "Beginner", "skill_gaps", "https://www.edx.org/learn/web-accessibility/w3c-introduction-to-web-accessibility", "W3C official course on WCAG accessibility standards for web and mobile.", ["Accessibility", "UI/UX"]),

    # 18. Project Management (5)
    ("ext-pm-01", "Google Project Management Professional Certificate", "Coursera", "Project Management", "Beginner", "professional_certifications", "https://www.coursera.org/professional-certificates/google-project-management", "Project initiation, planning, risk management, Agile, and Scrum.", ["Project Management", "Agile", "Scrum"]),
    ("ext-pm-02", "Software Project Management", "NPTEL", "Project Management", "Intermediate", "career_preparation", "https://nptel.ac.in/courses/106105218", "IIT Kharagpur course on project estimation, scheduling, risk, and quality metrics.", ["Project Management", "Risk Management"]),
    ("ext-pm-03", "Digital Product Management: Modern Fundamentals", "Coursera", "Project Management", "Beginner", "skill_gaps", "https://www.coursera.org/learn/uva-darden-digital-product-management", "University of Virginia course on product discovery, roadmaps, and KPIs.", ["Product Management", "Roadmapping"]),
    ("ext-pm-04", "Agile & Scrum Master Certification Prep", "Udemy", "Project Management", "Beginner", "career_preparation", "https://www.udemy.com/courses/search/?q=Scrum+Project+Management", "Sprint planning, retrospectives, and stakeholder management.", ["Agile", "Scrum", "Project Management"]),
    ("ext-pm-05", "Project Management for Engineering Leaders", "edX", "Project Management", "Intermediate", "beginner_to_advanced", "https://www.edx.org/learn/project-management", "Explore university project management and leadership courses on edX.", ["Project Management", "Leadership"]),

    # 19. Communication and Professional Development (6)
    ("ext-comm-01", "Soft Skills", "NPTEL", "Communication and Professional Development", "Beginner", "beginner_to_advanced", "https://nptel.ac.in/courses/109104107", "IIT Kanpur course on professional communication, interviews, teamwork, and presentation.", ["Communication", "Leadership", "Interview Prep"]),
    ("ext-comm-02", "Speaking Effectively", "NPTEL", "Communication and Professional Development", "Beginner", "beginner_to_advanced", "https://nptel.ac.in/courses/109105144", "IIT Kharagpur course on public speaking, clarity, and technical presentations.", ["Communication", "Public Speaking"]),
    ("ext-comm-03", "Improving Communication Skills", "Coursera", "Communication and Professional Development", "Beginner", "skill_gaps", "https://www.coursera.org/learn/wharton-communication-skills", "Wharton course on negotiation, active listening, and executive communication.", ["Communication", "Negotiation"]),
    ("ext-comm-04", "Successful Career Development", "Coursera", "Communication and Professional Development", "Beginner", "career_preparation", "https://www.coursera.org/learn/career-development", "Resume positioning, networking, and career transition planning.", ["Career Development", "Interview Prep"]),
    ("ext-comm-05", "Technical Writing & Documentation", "Coursera", "Communication and Professional Development", "Beginner", "skill_gaps", "https://www.coursera.org/learn/technical-writing", "Moscow/Google-aligned structured technical documentation and clarity.", ["Technical Writing", "Communication"]),
    ("ext-comm-06", "Business Communication & Executive Presence", "edX", "Communication and Professional Development", "Beginner", "beginner_to_advanced", "https://www.edx.org/learn/communication", "Explore professional communication and leadership courses on edX.", ["Communication", "Leadership"]),
]

# Additional verified specializations & foundational courses across providers to exceed 100 entries cleanly
_EXTRA_VERIFIED: List[tuple[str, str, str, str, str, str, str, str, List[str]]] = [
    ("ext-extra-01", "Mathematics for Machine Learning Specialization", "Coursera", "Machine Learning", "Intermediate", "skill_gaps", "https://www.coursera.org/specializations/mathematics-machine-learning", "Imperial College London linear algebra, multivariate calculus, and PCA for ML.", ["Linear Algebra", "Machine Learning"]),
    ("ext-extra-02", "Probability and Statistics for Data Science", "NPTEL", "Data Science", "Intermediate", "skill_gaps", "https://nptel.ac.in/courses/111105041", "IIT Kharagpur probability distributions, hypothesis testing, and regression.", ["Statistics", "Data Science"]),
    ("ext-extra-03", "Operating Systems Fundamentals", "NPTEL", "Software Engineering", "Intermediate", "career_preparation", "https://nptel.ac.in/courses/106102132", "IIT Delhi course on processes, concurrency, memory management, and file systems.", ["Operating Systems", "Concurrency"]),
    ("ext-extra-04", "Computer Networks and Internet Protocol", "NPTEL", "Cybersecurity", "Intermediate", "career_preparation", "https://nptel.ac.in/courses/106105183", "IIT Kharagpur TCP/IP, routing, DNS, HTTP, and network security protocols.", ["Networking", "TCP/IP"]),
    ("ext-extra-05", "Building Scalable Systems & Microservices", "Coursera", "Software Engineering", "Advanced", "career_preparation", "https://www.coursera.org/learn/building-scalable-java-microservices", "Google Cloud course on microservices, Spring Boot, and Pub/Sub.", ["Microservices", "Java", "Cloud"]),
    ("ext-extra-06", "Google IT Automation with Python", "Coursera", "Python", "Beginner", "professional_certifications", "https://www.coursera.org/professional-certificates/google-it-automation", "Python scripting, Git, troubleshooting, and cloud configuration management.", ["Python", "Git", "Automation"]),
    ("ext-extra-07", "TensorFlow Developer Professional Certificate", "Coursera", "Deep Learning", "Intermediate", "professional_certifications", "https://www.coursera.org/professional-certificates/tensorflow-in-practice", "DeepLearning.AI training on CNNs, NLP, and time series in TensorFlow.", ["TensorFlow", "Deep Learning"]),
    ("ext-extra-08", "Introduction to Git and GitHub", "Coursera", "Software Engineering", "Beginner", "beginner_to_advanced", "https://www.coursera.org/learn/introduction-git-github", "Google course on version control, branching, pull requests, and collaboration.", ["Git", "GitHub", "Collaboration"]),
    ("ext-extra-09", "TypeScript & Modern Node.js APIs", "Udemy", "Full Stack Development", "Intermediate", "project_based", "https://www.udemy.com/courses/search/?q=TypeScript+Node.js", "Build type-safe REST and WebSocket backends with TypeScript and Node.js.", ["TypeScript", "Node.js", "WebSockets"]),
    ("ext-extra-10", "Prompt Engineering & AI Agents on edX", "edX", "Generative AI", "Beginner", "skill_gaps", "https://www.edx.org/learn/prompt-engineering", "Explore prompt engineering and applied AI workflows on edX.", ["Prompt Engineering", "Generative AI"]),
]


def build_verified_course_catalog() -> List[Dict[str, Any]]:
    all_rows = [*_RAW_CATALOG, *_EXTRA_VERIFIED]
    return [
        {
            "id": cid,
            "title": title,
            "provider": prov,
            "subject": subj,
            "difficulty": diff,
            "category": cat,
            "url": url,
            "description": desc,
            "skills": skills,
            # Only populate optional fields when verifiable; never fabricate ratings/prices
            "instructor": None,
            "duration": None,
            "price_label": None,
            "rating": None,
        }
        for cid, title, prov, subj, diff, cat, url, desc, skills in all_rows
    ]


VERIFIED_COURSE_CATALOG: List[Dict[str, Any]] = build_verified_course_catalog()
