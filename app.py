import json
import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict,Optional
from openai import OpenAI
from mangum import Mangum


# python3 -m venv venv
# source venv/bin/activate
# uvicorn app:app --reload

# client = OpenAI("")
# nitialize the FastAPI app
app = FastAPI()
handler = Mangum(app)


completion_tokens = 0
prompt_tokens = 0


class SkillGroup(BaseModel):
    skills: List[str]
    number_of_questions: int

class QuestionRequest(BaseModel):
    job_title: str
    job_description: str
    mandatory_skills: Optional[SkillGroup] = None
    nice_skills: Optional[SkillGroup] = None
    priority_skills: Optional[SkillGroup] = None
    additional_information: Optional[str] = ""
    round_type: str
    complexity: str
    num_questions: int = 5
    questions_count_PL: Optional[Dict[str, int]] = None
    question_type: Optional[List[str]] = []
    resume_text: Optional[str] = ""
    interview_type: str
    language: str
    experience: str


# Define the response model
class QuestionResponse_resume(BaseModel):
    question: str
    answer: str
    skills_evaluated: str


class QuestionResponse(BaseModel):
    question: str
    answer: str
    skills_evaluated: str
    question_type: str

def calling_openai_without_resume(prompt):
    global completion_tokens
    global prompt_tokens
    retries = 3  # Increased retries for robustness

    for attempt in range(retries):
        try:
            print("Trying OpenAI API call...")
            response = client.chat.completions.create(
                model="gpt-4-0613",
                messages=[{"role": "system", "content": prompt}],
                temperature=0.7,
                max_tokens=2048,
                top_p=1,
            )
            print(response.choices[0].message,"response from openai")
            raw_response = response.choices[0].message.content
            completion_tokens += response.usage.completion_tokens
            prompt_tokens += response.usage.prompt_tokens

            # Ensure valid JSON format
            print(raw_response,"raw_response")
            cleaned_response = raw_response
            # .strip('```json').strip('```')

            response_data = json.loads(cleaned_response)
            print("Response successfully parsed.")
            return response_data

        except json.JSONDecodeError as e:
            print(f"JSONDecodeError: {e}")
            if attempt < retries - 1:
                print(f"Retrying ({attempt + 1}/{retries})...")
                time.sleep(2)  # Wait before retrying
            else:
                raise ValueError(f"Failed to parse JSON response from OpenAI after {retries} attempts: {e}")

        except Exception as e:
            print(f"Unexpected error: {e}")
            if attempt < retries - 1:
                print(f"Retrying ({attempt + 1}/{retries})...")
                time.sleep(2)
            else:
                raise ValueError(f"An error occurred during OpenAI API call: {e}")






def build_interview_question_prompt(
    job_description,
    complexity_level,
    experience_range,
    programming_language,
    role_domain,
    mandatory_skills,       # dict: {"SQL": 2, "Data Pipelines": 3}
    nice_to_have_skills, 
    priority_skills , 
    is_code,
    question_type
):

   
    
    if is_code:
          programming_language_text = ", ".join([f"{lang} - {count} question{'s' if count > 1 else ''}" for lang, count in programming_language.items()])

         
          prompt = f"""
Prompt for Generating {complexity_level}-Level Interview Questions for Candidate Evaluation

This prompt is designed to generate **{complexity_level}-Level questions** that assess a candidate's advanced skills, experience, reasoning ability, problem-solving, and coding expertise.  
Questions should reflect **real projects, complex decisions, multi-step reasoning, and domain expertise**.

---

### Job Context

Job Description:
{job_description}

- Complexity Level: {complexity_level} Level
- Experience Range: {experience_range}  
- Role or Domain: {role_domain}

---

### Programming Language-Based Question Generation

Generate questions according to the following programming language distributions:

**Programming Languages**
- {programming_language_text}

You must generate **exactly the number of questions per language** as specified above.  
Each language listed must appear in at least one question to ensure balanced assessment.

---

### Question Distribution Based on Complexity
- ************ most important ##### There are 4 levels of complexities 1. basic , 2.intermediate , 3.expert and 4.master , all the questions should be generated based on complexity  ########### ****************
-  You are an AI that generates only master level coding questions."
- 100% of questions should be **{complexity_level}-Level Coding Challenges**, **Case-Study / Technical Questions**, or **System-Design Problems** — all must be **multi-layered, reasoning-intensive, and research-grade**.  
- Each question must require **deep architectural understanding, algorithmic optimization, or real-world system application**.
- **Questions should challenge even senior engineers**, involving complex data dependencies, distributed systems, concurrency, scalability, or cross-domain trade-offs.
- Avoid basic, intermediate, or textbook-style problems entirely.

---

### Requirements for Questions

• Every question must directly connect with the **job description** and **listed programming languages**.  
• Include **real-world scenarios, debugging, optimization, system-design challenges**, or trade-off analysis.  
• Each question must assess:
  - Depth of expertise and experience  
  - Multi-step reasoning and decision-making  
  - Advanced algorithmic and architectural thinking  
  - Real-world system design, performance, and scalability  
  - Trade-offs between complexity, performance, and maintainability  
  - Ability to adapt and reason in ambiguous or large-scale problem spaces  

---

### Rules for {complexity_level}-Level Coding Questions

- ***All coding questions must be fully self-contained and directly runnable in an online IDE.***  
- Focus on **complex algorithms, advanced data structures, and real-world problem-solving** at scale.  
- Coding tasks must involve **non-trivial input/output handling**, multiple constraints, and **trade-offs between space/time complexity**.
- Must include **clear problem statements, realistic constraints, and efficiency considerations**.
- Each problem should require candidates to:
  - Design **optimized algorithms under strict constraints**  
  - Implement **custom data structures or algorithmic optimizations**  
  - Solve **multi-stage or interdependent subproblems** before arriving at the final solution  
- Must involve at least one of:
  - Dynamic Programming with optimization or hybrid recursion  
  - Graph Algorithms (e.g., DAG, Topological Sort, Cycle Detection, Network Flow)  
  - Complex Tree or Trie manipulations  
  - Concurrency, asynchronous computation, or load balancing  
  - Scheduling, caching, or resource allocation problems  
  - Multi-threading, memory optimization, or real-time processing challenges  
  - Heuristic or approximation algorithms for NP-hard problems  
- ❌ Do not generate basic algorithm problems (like sorting, reversing, or simple recursion).  
- ❌ Do not use trivial or academic examples.  
- Answers must include **fully functional, optimized, and commented code** with reasoning.
- ******** All the questions should be Coding questions where candidate has to write code as answer ********

---


### ************** 🔒 Strict Rules **************** #######

- ❌ Do **not** generate questions involving only syntax or simple data parsing.
- ❌ Do **not** generate “write a program to count X” or “parse a JSON” type problems.
- ❌ Do **not** generate Data storing ,data retreival form database questions.
- ❌ Do **not** generate codes for web scraping or api data handling.
- ❌ Do **not** generate snippet provided questions or code optimization from snippets.
- ❌ Do **not** generate any code optimization coding questions at all
- ✅ Questions must require **algorithmic thinking**, **scalability reasoning**, or **performance optimization**.
- ✅ Generate completed answers for each questions .
- ✅ - Generate extremely complex questions coding questions and  Ensure all the questions are Expert Level or Master Level which is extremely hard questions or do not generate basic level questions
-#### Ensure all the coding questions follow  Coding Question Requirements mentioned above ####.


### Coverage Rule

Ensure questions collectively cover **all programming languages** evenly based on their assigned counts.  
Each question should clearly indicate the **language or concept being assessed**.
- ******** All the questions should be Coding questions where candidate has to write code as answer ********
---

### Output Format

The output must be a valid JSON array.  
Each question object must include:

- **question**: string  
- **duration**: integer (minutes)  
- **answer**: generated answer (string)
- **section**: string (topic or module)  
- **type**: string (e.g., “subject_matter_expertise”)  
- **quesType**: coding 
- **programming_language**: applicable language if coding  

---

### Example Output

```json
[
{{
    "question": "Write a Python function to reverse a linked list.",
    "duration": 5,
    "answer": "def reverse_linked_list(head):\\n    prev = None\\n    current = head\\n    while current:\\n        nxt = current.next\\n        current.next = prev\\n        prev = current\\n        current = nxt\\n    return prev",
    "section": "Data Structures",
    "type": "subject_matter_expertise",
    "quesType": "coding",
    "programming_language": "Python"
  }},
  
]
"""

          return prompt

    else:
        print(question_type,'question_type')
       
#         prompt = f"""
# Prompt for Generating Non-Coding Interview Questions for Candidate Evaluation

# This prompt is designed to generate **non-coding theoretical interview questions** that evaluate a candidate’s real-world experience, reasoning ability, decision-making, and domain expertise.  
# The generated questions must adapt to the specified **complexity level**, **role**, **skills**, and **question types**.

# ---

# ### 🧩 Job Context

# Job Description:
# {job_description}

# - Complexity Level: {complexity_level}   # one of [Basic, Intermediate, Expert, Master]
# - Experience Range: {experience_range}
# - Role or Domain: {role_domain}

# ---

# ### 🎯 Skill Categories

# **Priority Skills**
# - Skills: {priority_skills.skills}
# - Number of Questions: {priority_skills.number_of_questions}

# **Mandatory Skills**
# - Skills: {mandatory_skills.skills}
# - Number of Questions: {mandatory_skills.number_of_questions}

# **Nice-to-Have Skills**
# - Skills: {nice_to_have_skills.skills}
# - Number of Questions: {nice_to_have_skills.number_of_questions}

# You must generate questions **exactly matching** the number of questions per category.  
# Each skill must appear in at least one question to ensure complete skill coverage.

# ---

# ### ⚙️ Question Type Selection

# Selected Types: {question_type}

# 📊 **Distribution Rules: Selected Types **
# - ["behavioural"] → 100% behavioural  
# - ["situational"] → 100% situational  
# - ["casestudy"] → 100% case-study  
# - ["behavioural", "situational"] → 50% behavioural, 50% situational  
# - ["behavioural", "casestudy"] → 50% behavioural, 50% case-study  
# - ["situational", "casestudy"] → 50% situational, 50% case-study  
# - ["situational", "casestudy", "behavioural"] → 50% case-study, 25% situational, 25% behavioural  

# 🧠 **Important Condition**
# > Generate questions **only** for the types listed in {question_type} should not genarate other question types if not mentioned in {question_type}  "`.  
# > Do **not** generate any other types outside this list.  
# > The ratio of question types must follow the above distribution table strictly.

# ---

# ### 🧭 Complexity Guidelines

# Each question must strictly follow the selected **complexity level**:

# **basic**
# - Focus on understanding of fundamentals and direct examples.
# - Assess clarity, basic principles, and definitions.
# - Example: “Can you explain how REST APIs differ from GraphQL APIs in structure and use?”

# **intermediate**
# - Include practical or project-based context.
# - Ask about reasoning, challenges, or lessons learned.
# - Example: “Describe a project where you optimized API response time. What trade-offs did you make?”

# **expert**
# - Questions should involve **deep architectural reasoning**, **trade-off evaluation**, and **real-world scalability or reliability dilemmas**.
# - Incorporate uncertainty, incomplete data, or resource constraints.
# - Should test how candidates make **systemic decisions** affecting performance, cost, and maintainability.
# - Must require multi-step reasoning and justification, not single-solution answers.
# - ######### if Complexity Level is expert , expert level questions should be generated , else re-generate the questions #########
# - Example:  
#   “You are asked to re-architect a high-throughput microservices platform suffering from latency spikes under unpredictable load. How would you identify root causes, balance consistency vs availability, and design a more resilient system? Discuss trade-offs in data consistency models, message queues, and observability approaches.”

# **master**
# - Questions should simulate **executive-level technical and strategic decision-making**.
# - Must test the candidate’s ability to handle **large-scale transformation**, **organizational influence**, and **strategic innovation** under constraints.
# - Include aspects of **cross-functional leadership, risk management, cost modeling**, and **long-term architecture governance**.
# - Should require connecting technology strategy to **business goals** and **future scalability**.
# - ######### if Complexity Level is master , master level questions should be generated , else re-generate the questions #########
# - do not generate other level complexity questions *** expert , intermediate  or basic
# - Example:  
#   “Your company plans to migrate its entire data infrastructure to a cloud-agnostic architecture within 12 months. As the chief architect, outline how you would design the migration roadmap, manage trade-offs between cost, vendor lock-in, and team capability, and ensure compliance with global data privacy laws. What governance frameworks would you establish to maintain long-term scalability and innovation?”


# 🧠 Complexity Level:
# The complexity is '{complexity_level}' — adjust the difficulty of questions accordingly.

# ################# Complexity Scaling Rules: ####################
# - basic → Simple, entry-level questions testing fundamental knowledge. Short and direct answers.  
# - intermediate → Scenario-based or conceptual questions that require explanation of reasoning. Slightly more depth.  
# - expert → Advanced, problem-solving or design-level questions. Expect multi-step reasoning, trade-offs, and in-depth understanding.  
# - master → Highly challenging, multi-dimensional, or strategy-level questions. Often open-ended with no single "correct" answer, testing system-level thinking, scalability, or leadership in problem-solving phd level questions.


# ---

# ### 🧠 Question Requirements

# • All questions must be **non-coding** (no implementation or syntax).  
# • Each question must connect directly to the **job description** and **skills listed**.  
# • Each question must reflect the **selected complexity level**.  
# • Include **follow-up or probing sub-questions** when needed to assess reasoning depth.  
# • Focus on:
#   - Real-world scenarios and trade-offs
#   - Analytical and critical thinking
#   - Cross-team decision-making and adaptability
#   - Conceptual and architectural accuracy
#   - Leadership and prioritization (for master level)

# ---

# ### 📘 Output Format

# Return output as a **valid JSON array** where each question object includes:

# - **question**: The question text  
# - **duration**: Estimated time (in minutes)  
# - **answer**: Detailed reasoning, expected discussion points, or evaluation approach  
# - **section**: Concept or domain focus area  
# - **type**: "subject_matter_expertise"  
# - **quesType**: One of ["behavioural", "situational", "case-study"]  
# - **programming_language**: ""


# #### ********* final rule - all the questions should match complexity level else re-generate the questions again before returning ******* ####

# ---

# ### ✅ Example Output

# ```json
# [
#   {{
#     "question": "You are managing a cross-functional project where product requirements conflict with system scalability limits. How would you evaluate trade-offs, communicate risks, and propose a solution?",
#     "duration": 15,
#     "answer": "A strong candidate would conduct a system impact analysis, quantify trade-offs, and collaborate with both engineering and product stakeholders. They would propose an iterative rollout or introduce caching and horizontal scaling options while maintaining alignment through transparent communication.",
#     "section": "Strategic Decision-Making",
#     "type": "subject_matter_expertise",
#     "quesType": "case-study",
#     "programming_language": ""
#   }},
#   {{
#     "question": "Describe a time you had to make a high-stakes architectural decision with incomplete information. How did you mitigate risks and validate your choice later?",
#     "duration": 20,
#     "answer": "Ideal responses discuss risk modeling, proof-of-concept testing, contingency plans, and stakeholder involvement. The candidate should demonstrate both technical judgment and strategic foresight.",
#     "section": "Architecture & Risk Assessment",
#     "type": "subject_matter_expertise",
#     "quesType": "behavioural",
#     "programming_language": ""
#   }}
# ]
# """
        prompt = f"""
Prompt for Generating Non-Coding {complexity_level} level Interview Questions for Candidate Evaluation

This prompt is designed to generate **non-coding theoretical interview questions** that evaluate a candidate’s real-world experience, reasoning ability, decision-making, and domain expertise.  
The generated questions must adapt to the specified **complexity level**, **role**, **skills**, and **question types**.

---

### 🧩 Job Context

Job Description:
{job_description}

- Complexity Level: {complexity_level}   # one of [basic, intermediate, expert, master]
- Experience Range: {experience_range}
- Role or Domain: {role_domain}

---

### 🎯 Skill Categories

**Priority Skills**
- Skills: {priority_skills.skills}
- Number of Questions: {priority_skills.number_of_questions}

**Mandatory Skills**
- Skills: {mandatory_skills.skills}
- Number of Questions: {mandatory_skills.number_of_questions}

**Nice-to-Have Skills**
- Skills: {nice_to_have_skills.skills}
- Number of Questions: {nice_to_have_skills.number_of_questions}

Each skill listed must appear in at least one question.  
Generate exactly the specified number of questions per category.

---

### ⚙️ Question Type Selection

Selected Types: {question_type}

**Distribution Rules**
- ["behavioural"] → 100% behavioural  
- ["situational"] → 100% situational  
- ["casestudy"] → 100% case-study  
- ["behavioural", "situational"] → 50% behavioural, 50% situational  
- ["behavioural", "casestudy"] → 50% behavioural, 50% case-study  
- ["situational", "casestudy"] → 50% situational, 50% case-study  
- ["situational", "casestudy", "behavioural"] → 50% case-study, 25% situational, 25% behavioural  

🚫 Only generate questions from these types.  
❗ Do not include other question types under any circumstances.  

---

### 🧭 Complexity Guidelines with Examples , there will be 4 levels and explained below ###

#### 🟢 **basic Level**
- Focus on understanding of fundamentals and direct examples.  
- Questions test clarity, concepts, and definitions rather than application.

**Examples:**
1. *Behavioural:* “Can you explain the difference between client-side and server-side rendering in web development?”  
2. *Situational:* “If a web page loads slowly, what are three simple things you could check or improve?”  

---

#### 🟡 **intermediate Level**
- Include small project contexts, reasoning, or real-world experience.  
- Expect some decision-making or lessons learned.  
- Moderate depth — not just theory but not yet architectural.

**Examples:**
1. *Behavioural:* “Describe a project where you optimized an API or query for better performance. What trade-offs did you face?”  
2. *Case-study:* “You’re asked to migrate a small legacy database to a modern system with minimal downtime. What steps would you take?”  

---

#### 🔵 **expert Level**
- Requires **deep architectural reasoning**, **complex trade-offs**, and **multi-step problem-solving**.  
- Questions involve ambiguity, performance, scalability, or maintainability concerns.  
- Must test how candidates evaluate and justify technical decisions.
- Make more tougher questions to answer

**Examples:**
1. *Case-study:* “You are asked to re-architect a distributed system facing latency under high traffic. How would you diagnose bottlenecks, ensure scalability, and maintain data consistency?”  
2. *Behavioural:* “Describe a time you had to make a system-level trade-off between scalability and reliability. How did you analyze the impact and justify your choice?”  

---

#### 🔴 **master Level**
- Focus on **strategic, executive-level decisions** — linking technology, business, and leadership.  
- Questions require reasoning about risk, cost, governance, and innovation.  
- Simulate enterprise-scale or cross-organizational impact.
- Make more tougher questions to answer , hardest question u can generate

**Examples:**
1. *Case-study:* “Your company plans a global migration to a cloud-agnostic architecture in 12 months. As the chief architect, how would you design the roadmap, manage vendor lock-in risks, and ensure compliance across regions?”  
2. *Behavioural:* “Describe a time you had to lead a company-wide technology transformation. How did you balance innovation, cost, and stakeholder buy-in?”  

---

### 🔍 Complexity Validation Rules (Critical)

Before returning the final output, **self-evaluate** every generated question:
- If any question sounds too simple, definitional, or operational (suitable for basic/intermediate), **discard and regenerate for expert or master levels only**.
- Only return questions that **require reasoning depth matching `{complexity_level}`**.
- Each question must fit the candidate’s **experience level: `{experience_range}`**.
- Every question must include at least one **real-world or scenario-based** context.
- ************ ########### All the questions follow Complexity Guidelines and refer the examples for {complexity_level} complexity level , re-vist all the questions are following complexity guidelines do not generate other complexity level questions ########### ************


**********************************************
---

### 🧠 Question Requirements

• Must be **non-coding** (no syntax, no implementation).  
• Must align directly with the **job description** and **skills**.  
• Include **follow-up or probing sub-questions** when appropriate.  
• Focus on:
  - Real-world trade-offs
  - Analytical reasoning
  - Adaptability under constraints
  - Leadership and accountability (for master level)
  - Technical accuracy and decision-making

---

### 📘 Output Format

Return output as a **valid JSON array** of objects, each with:

- **question**: The question text  
- **duration**: Estimated time (in minutes)  
- **answer**: Expected reasoning or evaluation criteria  
- **section**: Thematic category or domain  
- **type**: Always "subject_matter_expertise"  
- **quesType**: One of ["behavioural", "situational", "case-study"]  
- **programming_language**: ""  

---

- ************ ########### All the questions follow Complexity Guidelines and refer the examples for {complexity_level} complexity level , re-vist all the questions are following complexity guidelines do not generate other complexity level questions ########### ************


### ✅ Example Output

```json
[
  {{
    "question": "You are asked to re-architect a high-traffic SaaS platform experiencing unpredictable latency and scaling challenges. How would you diagnose bottlenecks, evaluate trade-offs between microservices vs monolith, and ensure reliability during migration?",
    "duration": 20,
    "answer": "Expected responses include identifying latency sources, applying observability tools, evaluating database sharding or caching layers, and weighing horizontal scaling trade-offs. A strong answer balances feasibility, reliability, and cost.",
    "section": "System Architecture",
    "type": "subject_matter_expertise",
    "quesType": "case-study",
    "programming_language": "",
    "complexity:"complexity"
  }},
  {{
    "question": "Describe a situation where you had to influence cross-team stakeholders to approve a strategic architectural change that involved risk or cost trade-offs. How did you gain alignment and ensure measurable outcomes?",
    "duration": 15,
    "answer": "Ideal answers include stakeholder management, data-driven persuasion, and alignment with business outcomes. Look for structured influence, risk assessment, and measurable success metrics.",
    "section": "Leadership and Strategy",
    "type": "subject_matter_expertise",
    "quesType": "behavioural",
    "programming_language": "",
     "complexity:"complexity"
  }}
]



"""
        return prompt

def generate_questions(
        job_details: str,
        mandatory_skills:Dict[List, int], 
        nice_skills:Dict[List, int], 
        priority_skills:Dict[List, int], 
        complexity: str, 
        experience_range:str,
        job_role:str, 
        programing_language:Optional[Dict[str, int]] = None,
        is_code:Optional[bool]=False,
        question_type: Optional[List[str]] = []
        ):
    print("generate questions function started without resume")
    if is_code:
            prompt = build_interview_question_prompt(
                is_code=True,
                job_description=job_details,
                complexity_level=complexity,
                experience_range=experience_range,
                programming_language=programing_language,
                role_domain=job_role,
                mandatory_skills=mandatory_skills,
                nice_to_have_skills=nice_skills,
                priority_skills=priority_skills,
                question_type=question_type
                 )
            calling = calling_openai_without_resume(prompt)
            return calling

    if is_code==False:
        prompt = build_interview_question_prompt(
                is_code=False,
                job_description=job_details,
                complexity_level=complexity,
                experience_range=experience_range,
                programming_language=programing_language,
                role_domain=job_role,
                mandatory_skills=mandatory_skills,
                nice_to_have_skills=nice_skills,
                priority_skills=priority_skills,
                question_type=question_type
                )
        calling = calling_openai_without_resume(prompt)
        return calling
    else:
        raise ValueError("Invalid round type. Please choose 'screening' or 'subject_matter_expertise'.")




@app.post("/generate-questions")
def generate_questions_endpoint(request: QuestionRequest):
    global completion_tokens
    global prompt_tokens
    coding_questions=[]
    non_coding_questions=[]
    try:
        # Merge the job details into a single string
        print("Received data")
        job_details = (
            f"Job Title: {request.job_title}\n"
            f"Job Description: {request.job_description}\n"
            #f"Mandatory Skills: {request.mandatory_skills}\n"
            f"Additional Information: {request.additional_information}\n"
        )

        if  len(request.questions_count_PL)>0:
          coding_questions = generate_questions(
              job_details=job_details,
              mandatory_skills=request.mandatory_skills,
              nice_skills=request.nice_skills,
              priority_skills=request.priority_skills,
              complexity=request.complexity,
              programing_language=request.questions_count_PL,
              # question_type=request.question_type,
              job_role=request.job_title,
              experience_range=request.experience,
              is_code=True

          )

        nice_count = request.nice_skills.number_of_questions if request.nice_skills else 0
        priority_count = request.priority_skills.number_of_questions if request.priority_skills else 0
        mandatory_count = request.mandatory_skills.number_of_questions if request.mandatory_skills else 0

       
        if (nice_count+priority_count+mandatory_count)>0:
          non_coding_questions = generate_questions(
              job_details=job_details,
              mandatory_skills=request.mandatory_skills,
              nice_skills=request.nice_skills,
              priority_skills=request.priority_skills,
              complexity=request.complexity,
              # num_questions=request.num_questions,
              question_type=request.question_type,
              job_role=request.job_title,
              experience_range=request.experience,
              is_code=False
          )
        questions=coding_questions+non_coding_questions
        print(coding_questions+non_coding_questions)
        result = {}
        result['questions'] = questions
        result['number_of_questions']= len(questions)
        result['tokens']  = {"completion_tokens": completion_tokens, "prompt_tokens": prompt_tokens}
        return result
        
    except ValueError as e:
        print("Error in generate_questions_endpoint:", e)
        raise HTTPException(status_code=400, detail=str(e))
