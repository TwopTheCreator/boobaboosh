# YO LISTEN UP YOU ABSOLUTE LEGEND
# THIS CODE GONNA MAKE A DAMN PONY BOUNCE ON YOUR SCREEN AND SCREAM AT YOU FOREVER
# IF THIS BREAKS ITS CUZ YOU DIDNT INSTALL THE DEPS YOU MUPPET

import tkinter as tk
from tkinter import Canvas, Entry, Label
from PIL import Image, ImageTk, ImageDraw
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
import pyttsx3
import threading
import time
import random
import io
import queue

# LOOK HERE DUMMY - THESE ARE THE GLOBAL VARS THAT MAKE THIS WHOLE THING WORK
# DONT TOUCH EM UNLESS YOU KNOW WHAT YOURE DOING (WHICH YOU PROBABLY DONT)
tokenizer = None
model = None
tts_engine = None
pony_window = None
pony_image_label = None
canvas = None
is_bouncing = False
current_y = 0
prompt_entry = None
pony_photo = None
speech_history = set()  # KEEPS TRACK OF WHAT THE PONY ALREADY SAID SO IT DONT REPEAT
speech_queue = queue.Queue()  # QUEUE FOR MANAGING SPEECH SO IT DONT OVERLAP
is_speaking = False
speech_worker_thread = None
tts_lock = threading.Lock()  # ensure only one thread access tts_engine internals at once
watchdog_thread = None
watchdog_stop_event = threading.Event()

# THIS FUNCTION SETS UP ALL THE AI BULLSHIT FOR TEXT GENERATION
# IT LOADS THE MODEL AND TOKENIZER SO THE PONY CAN SAY RANDOM CRAP
def initialize_ai_stuff():
    global tokenizer, model
    print("LOADING THE AI MODEL YOU IMPATIENT BASTARD...")
    print("THIS MIGHT TAKE A HOT MINUTE SO CHILL THE F OUT")
    
    # DISTILGPT2 IS A SMALL MODEL SO IT WONT DESTROY YOUR POTATO PC
    tokenizer = AutoTokenizer.from_pretrained("distilgpt2")
    model = AutoModelForCausalLM.from_pretrained("distilgpt2")
    
    # SET THIS SHIT TO EVAL MODE SO IT DOESNT TRY TO TRAIN OR WHATEVER
    model.eval()
    
    print("AI LOADED SUCCESSFULLY YA LUCKY DUCK")

# THIS INITIALIZES THE TEXT TO SPEECH ENGINE
# IT GONNA MAKE YOUR PONY ACTUALLY TALK OUT LOUD LIKE A REAL CREATURE
def initialize_tts():
    global tts_engine
    print("SETTING UP TTS SO THE PONY CAN YELL AT YOU...")
    
    # PYTTSX3 IS THE TTS LIBRARY CUZ ITS EASY AND WORKS OFFLINE
    tts_engine = pyttsx3.init()
    
    # MESS WITH THESE SETTINGS IF THE VOICE SOUNDS LIKE GARBAGE
    tts_engine.setProperty('rate', 180)  # FASTER SPEECH CUZ THE PONY IS ANGRY
    tts_engine.setProperty('volume', 1.0)  # MAX VOLUME TO SCREAM AT YOU
    
    print("TTS IS READY TO ROCK AND ROLL")

# THIS GENERATES TEXT USING THE AI MODEL
# IT TAKES A PROMPT AND SPITS OUT SOME WORDS THAT MIGHT MAKE SENSE
# IT ALSO MAKES SURE IT DONT REPEAT THE SAME SHIT OVER AND OVER
def generate_pony_speech(prompt="You are an idiot"):
    global tokenizer, model, speech_history
    
    print(f"GENERATING SOME INSULTS FOR THE PONY TO SCREAM...")
    
    # TRY MULTIPLE TIMES TO GET UNIQUE TEXT
    max_attempts = 10
    for attempt in range(max_attempts):
        # TOKENIZE THE INPUT PROMPT INTO NUMBERS THE MODEL UNDERSTANDS
        inputs = tokenizer(prompt, return_tensors="pt")
        
        # GENERATE NEW TEXT WITH SOME RANDOMNESS SO IT AINT BORING
        # USE DIFFERENT TEMPERATURE EACH TIME TO GET MORE VARIETY
        temp = random.uniform(0.8, 1.2)
        top_p = random.uniform(0.85, 0.98)
        
        with torch.no_grad():
            outputs = model.generate(
                inputs.input_ids,
                max_length=random.randint(40, 70),  # VARY THE LENGTH TOO
                num_return_sequences=1,
                do_sample=True,  # ADD RANDOMNESS YOU FEEL ME
                temperature=temp,  # HIGHER = MORE RANDOM AND CHAOTIC
                top_p=top_p,  # NUCLEUS SAMPLING TO KEEP IT SOMEWHAT COHERENT
                pad_token_id=tokenizer.eos_token_id,
                top_k=50,  # LIMIT TO TOP K TOKENS FOR MORE VARIETY
                repetition_penalty=1.2  # PENALIZE REPETITION
            )
        
        # DECODE THE OUTPUT BACK INTO ACTUAL WORDS
        generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # NORMALIZE THE TEXT FOR COMPARISON (LOWERCASE AND STRIP)
        normalized_text = generated_text.lower().strip()
        
        # CHECK IF WE ALREADY SAID THIS EXACT THING
        if normalized_text not in speech_history:
            # ADD TO HISTORY SO WE DONT SAY IT AGAIN
            speech_history.add(normalized_text)
            
            # IF HISTORY GETS TOO BIG CLEAR THE OLDEST ONES
            if len(speech_history) > 100:
                # CONVERT TO LIST, REMOVE FIRST 20, CONVERT BACK
                history_list = list(speech_history)
                speech_history = set(history_list[20:])
            
            print(f"GENERATED UNIQUE TEXT (ATTEMPT {attempt + 1})")
            return generated_text
        else:
            print(f"TEXT WAS REPEATED, TRYING AGAIN (ATTEMPT {attempt + 1})")
    
    # IF WE COULDNT GET UNIQUE TEXT AFTER MAX ATTEMPTS JUST RETURN THE LAST ONE
    # AND CLEAR SOME HISTORY SO WE CAN USE THEM AGAIN LATER
    print("COULDNT GET UNIQUE TEXT, CLEARING SOME HISTORY AND USING LAST GENERATION")
    if len(speech_history) > 20:
        history_list = list(speech_history)
        speech_history = set(history_list[10:])
    
    return generated_text

# THIS MAKES THE PONY ACTUALLY SPEAK THE TEXT OUT LOUD
# IT RUNS IN A SEPARATE THREAD SO IT DONT FREEZE THE WHOLE DAMN PROGRAM
# ALSO MANAGES A QUEUE SO SPEECHES DONT OVERLAP
def speak_text(text):
    global tts_engine, speech_queue
    
    # ADD THE TEXT TO THE QUEUE
    speech_queue.put(text)
    
    # START THE SPEECH WORKER IF IT AINT RUNNING
    start_speech_worker()

# THIS WORKER PROCESSES THE SPEECH QUEUE
# IT MAKES SURE ONLY ONE THING TALKS AT A TIME
def speech_worker():
    global tts_engine, speech_queue, is_speaking
    
    while True:
        try:
            # GET THE NEXT TEXT FROM THE QUEUE (WAIT UP TO 1 SECOND)
            text = speech_queue.get(timeout=1)
            
            is_speaking = True
            print(f"PONY SCREAMS: {text}")

            # ACTUALLY SPEAK THE TEXT - guard TTS calls with a lock in case watchdog interacts
            try:
                with tts_lock:
                    tts_engine.say(text)
                    tts_engine.runAndWait()
            except Exception as e:
                print(f"TTS ERROR WHILE SPEAKING: {e}")

            is_speaking = False
            
            # MARK THE TASK AS DONE
            speech_queue.task_done()
            
        except queue.Empty:
            # NO TEXT IN QUEUE, KEEP WAITING
            continue
        except Exception as e:
            print(f"ERROR IN SPEECH WORKER: {e}")
            is_speaking = False

# START THE SPEECH WORKER THREAD
def start_speech_worker():
    global speech_worker_thread
    
    # CHECK IF WORKER ALREADY EXISTS AND IS ALIVE
    try:
        if speech_worker_thread.is_alive():
            return
    except:
        pass
    
    # CREATE AND START THE WORKER THREAD
    speech_worker_thread = threading.Thread(target=speech_worker, daemon=True)
    speech_worker_thread.start()


# WATCHDOG: MAKES SURE THE SPEECH KEEPS GOING. IF THE SPEECH WORKER DIES OR THE QUEUE STALLS,
# IT WILL RESTART THE WORKER AND/OR ADD A FALLBACK SPEECH MESSAGE SO THE TTS NEVER STOPS.
def watchdog_loop():
    global speech_worker_thread, watchdog_stop_event

    print("WATCHDOG: started")

    # Keep monitoring until told to stop
    while not watchdog_stop_event.is_set():
        try:
            # If the worker thread is missing or dead, restart it
            restarted = False
            if speech_worker_thread is None or not getattr(speech_worker_thread, "is_alive", lambda: False)():
                print("WATCHDOG: speech worker not alive, restarting")
                start_speech_worker()
                restarted = True

            # If queue has been empty for a while and nothing is speaking, push a low-priority fallback
            if speech_queue.empty() and not is_speaking:
                # enqueue a short fallback to ensure TTS activity
                fallback = random.choice([
                    "I am still here.",
                    "The pony never sleeps.",
                    "Keep listening.",
                    "This will never end.",
                ])
                # Avoid flooding by checking recent history
                if fallback.lower() not in speech_history:
                    print("WATCHDOG: queue empty, enqueuing fallback speech")
                    speech_queue.put(fallback)

            # Sleep a short while before next health check
            time.sleep(2 if not restarted else 1)

        except Exception as e:
            print(f"WATCHDOG ERROR: {e}")
            time.sleep(2)


def start_watchdog():
    global watchdog_thread, watchdog_stop_event

    # If watchdog already running, do nothing
    try:
        if watchdog_thread and watchdog_thread.is_alive():
            return
    except:
        pass

    watchdog_stop_event.clear()
    watchdog_thread = threading.Thread(target=watchdog_loop, daemon=True)
    watchdog_thread.start()


def stop_watchdog():
    watchdog_stop_event.set()

# THIS FUNCTION MAKES THE PONY BOUNCE UP AND DOWN
# IT ANIMATES THE VERTICAL POSITION TO CREATE THAT BOUNCY EFFECT
def bounce_pony():
    global is_bouncing, current_y, pony_window, pony_image_label
    
    if not is_bouncing or pony_image_label is None:
        return
    
    # BOUNCE PARAMETERS - MESS WITH THESE IF YOU WANT DIFFERENT BOUNCES
    bounce_height = 40  # HOW HIGH THE PONY JUMPS IN PIXELS
    
    # USE SINE WAVE FOR SMOOTH BOUNCING MOTION
    import math
    current_y = abs(int(bounce_height * (1 + math.sin(time.time() * 15))))
    
    # GET SCREEN DIMENSIONS
    screen_height = pony_window.winfo_screenheight()
    
    # POSITION AT BOTTOM RIGHT WITH BOUNCE OFFSET
    new_y = screen_height - 300 - current_y
    
    # UPDATE THE LABEL POSITION
    pony_image_label.place(x=pony_window.winfo_screenwidth() - 250, y=new_y)
    
    # CALL THIS FUNCTION AGAIN AFTER A SHORT DELAY FOR ANIMATION
    pony_window.after(30, bounce_pony)

# THIS CREATES A PONY IMAGE PROGRAMMATICALLY CUZ WE AINT GOT NO PNG FILE
# IT MAKES A TRANSPARENT PNG WITH A PONY DRAWN ON IT
def create_pony_image():
    print("CREATING A PONY IMAGE FROM SCRATCH CUZ YOU DIDNT PROVIDE ONE...")
    
    # CREATE A NEW IMAGE WITH TRANSPARENCY (RGBA MODE)
    width, height = 200, 200
    image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    
    # DRAW THE PONY BODY (FACING LEFT)
    # BODY
    draw.ellipse([80, 100, 160, 160], fill=(255, 182, 193, 255), outline=(0, 0, 0, 255), width=2)
    
    # HEAD
    draw.ellipse([30, 60, 90, 110], fill=(255, 182, 193, 255), outline=(0, 0, 0, 255), width=2)
    
    # LEGS
    draw.rectangle([90, 160, 105, 190], fill=(255, 182, 193, 255), outline=(0, 0, 0, 255), width=2)
    draw.rectangle([125, 160, 140, 190], fill=(255, 182, 193, 255), outline=(0, 0, 0, 255), width=2)
    
    # EYE (ANGRY LOOKING)
    draw.ellipse([45, 75, 55, 85], fill=(0, 0, 0, 255))

    # ANGRY EYEBROW
    draw.line([40, 73, 60, 70], fill=(0, 0, 0, 255), width=3)
    
    # EAR
    draw.polygon([35, 60, 45, 40, 55, 60], fill=(255, 182, 193, 255), outline=(0, 0, 0, 255))
    
    # MANE (PURPLE AND SPIKY CUZ ANGRY)
    draw.ellipse([15, 50, 50, 85], fill=(138, 43, 226, 255), outline=(0, 0, 0, 255), width=2)
    draw.polygon([25, 50, 30, 35, 35, 50], fill=(138, 43, 226, 255), outline=(0, 0, 0, 255))
    
    # TAIL (ALSO PURPLE AND SPIKY)
    draw.ellipse([150, 110, 180, 145], fill=(138, 43, 226, 255), outline=(0, 0, 0, 255), width=2)
    
    # ANGRY MOUTH
    draw.arc([35, 88, 65, 105], start=180, end=360, fill=(0, 0, 0, 255), width=2)
    
    # NOSTRILS
    draw.ellipse([48, 95, 52, 99], fill=(0, 0, 0, 255))
    
    print("PONY IMAGE CREATED SUCCESSFULLY")
    return image

# THIS CREATES THE ACTUAL PONY WINDOW AT BOTTOM RIGHT OF SCREEN
# IT SETS UP THE INVISIBLE WINDOW AND LOADS THE PONY IMAGE
def create_pony_window():
    global pony_window, pony_image_label, pony_photo
    
    print("CREATING THE INVISIBLE PONY WINDOW AT THE BOTTOM RIGHT...")
    
    # CREATE THE MAIN WINDOW
    pony_window = tk.Tk()
    pony_window.title("ANGRY PONY")
    
    # MAKE THE WINDOW INVISIBLE (NO FRAME, NO BACKGROUND)
    pony_window.overrideredirect(True)  # REMOVE WINDOW DECORATIONS
    pony_window.attributes('-topmost', True)  # ALWAYS ON TOP
    
    # MAKE THE WINDOW TRANSPARENT ON WINDOWS
    try:
        pony_window.attributes('-transparentcolor', 'black')
    except:
        pass
    
    # TRY ALPHA TRANSPARENCY
    try:
        pony_window.attributes('-alpha', 1.0)
    except:
        pass
    
    # SET WINDOW SIZE
    window_width = 250
    window_height = 250
    
    # GET SCREEN DIMENSIONS TO POSITION AT BOTTOM RIGHT
    screen_width = pony_window.winfo_screenwidth()
    screen_height = pony_window.winfo_screenheight()
    
    # CALCULATE POSITION FOR BOTTOM RIGHT CORNER
    x_position = screen_width - window_width - 20
    y_position = screen_height - window_height - 70  # LEAVE SPACE FOR TASKBAR
    
    # SET WINDOW POSITION AND SIZE
    pony_window.geometry(f"{window_width}x{window_height}+{x_position}+{y_position}")
    
    # SET BACKGROUND TO BLACK SO IT CAN BE TRANSPARENT
    pony_window.configure(bg='black')
    
    # CREATE OR LOAD THE PONY IMAGE
    pony_image = create_pony_image()
    
    # CONVERT TO PHOTOIMAGE FOR TKINTER
    pony_photo = ImageTk.PhotoImage(pony_image)
    
    # CREATE LABEL WITH THE PONY IMAGE
    pony_image_label = tk.Label(pony_window, image=pony_photo, bg='black', borderwidth=0)
    pony_image_label.place(x=25, y=25)
    
    # START BOUNCING IMMEDIATELY
    global is_bouncing
    is_bouncing = True
    bounce_pony()
    
    # MAKE THE PONY START TALKING AUTOMATICALLY AFTER 2 SECONDS
    pony_window.after(2000, infinite_pony_talk)
    
    print("INVISIBLE PONY WINDOW CREATED SUCCESSFULLY")

# THIS FUNCTION MAKES THE PONY TALK INFINITELY
# IT KEEPS GENERATING NEW PROMPTS AND SPEECHES FOREVER
def infinite_pony_talk():
    global pony_window, is_speaking
    
    if pony_window is None:
        return
    
    # ONLY GENERATE NEW SPEECH IF THE PONY AINT CURRENTLY SPEAKING
    if not is_speaking:
        print("PONY IS AUTONOMOUSLY DECIDING TO SCREAM AT YOU AGAIN...")
        
        # HUGE LIST OF INSULT PROMPTS FOR THE AI TO EXPAND ON
        # THIS GIVES MORE VARIETY SO IT DONT GET BORING
        insult_prompts = [
            "You stupid idiot, you",
            "Hey moron, listen up",
            "You dumbass, what the hell",
            "Why are you so stupid",
            "You absolute fool, you're",
            "Listen here you clown",
            "What kind of idiot are you",
            "You're such a dumbass that",
            "Hey dipshit, why don't you",
            "You incompetent fool, you can't even",
            "What the hell is wrong with you",
            "Are you seriously that dumb",
            "You braindead moron, how do you",
            "Listen up butthead, you need to",
            "Holy crap you're useless",
            "What a complete waste of space you",
            "You're about as smart as a",
            "How did someone so stupid even",
            "You absolute nincompoop, you just",
            "What kind of buffoon would",
            "You're such an imbecile that",
            "Hey numbskull, did you really think",
            "You dimwitted buffoon, why would you",
            "What sort of jackass decides to",
            "You're so incompetent that even",
            "Listen here you absolute dunce",
            "How can anyone be as dumb as",
            "You're the biggest idiot I've ever",
            "What a completely moronic thing to",
            "You knucklehead, that's the dumbest",
            "Are you even capable of thinking",
            "You simpleton, how hard is it to",
            "What an absolute joke you are",
            "You're so stupid it's actually impressive",
            "Hey bonehead, maybe try using your brain",
            "You're such a disaster that",
            "What kind of nincompoop thinks that",
            "You blockhead, that makes no sense",
            "How are you even functioning with that",
            "You're the definition of incompetence",
        ]
        
        # PICK A RANDOM INSULT PROMPT
        prompt = random.choice(insult_prompts)
        print(f"USING PROMPT: {prompt}")
        
        # GENERATE SOME TEXT FOR THE PONY TO SCREAM BASED ON THE PROMPT
        generated_text = generate_pony_speech(prompt)
        
        # MAKE THE PONY SPEAK IT
        speak_text(generated_text)
    else:
        print("PONY IS STILL SPEAKING, WAITING FOR IT TO FINISH...")
    
    # SCHEDULE NEXT TALK IMMEDIATELY AFTER A SHORT DELAY
    # THIS CREATES THE INFINITE LOOP
    next_talk_delay = random.randint(1000, 3000)  # 1-3 SECONDS BETWEEN SPEECHES
    pony_window.after(next_talk_delay, infinite_pony_talk)

# THIS IS THE MAIN FUNCTION THAT STARTS EVERYTHING
# IT INITIALIZES ALL THE COMPONENTS AND RUNS THE GUI LOOP
def main():
    print("=" * 60)
    print("INFINITE ANGRY AUTONOMOUS PONY PROGRAM")
    print("THE PONY WILL SCREAM AT YOU FOREVER AND NEVER REPEAT")
    print("CREATED BY SOME MADLAD WHO CODES WITH ATTITUDE")
    print("=" * 60)
    
    # INITIALIZE ALL THE COMPONENTS
    print("\nSTEP 1: INITIALIZING AI MODEL...")
    initialize_ai_stuff()
    
    print("\nSTEP 2: INITIALIZING TEXT TO SPEECH...")
    initialize_tts()
    
    print("\nSTEP 3: CREATING INVISIBLE PONY WINDOW...")
    create_pony_window()
    # START THE WATCHDOG TO ENSURE TTS KEEPS RUNNING
    start_watchdog()
    
    print("\nALL SYSTEMS GO! THE PONY IS NOW INFINITELY AUTONOMOUS!")
    print("IT WILL CONSTANTLY SCREAM UNIQUE INSULTS AT YOU FOREVER")
    print("CLOSE THE PROGRAM WITH CTRL+C IN THE TERMINAL WHEN YOURE DONE")
    print("(OR JUST LEAVE IT RUNNING AND SUFFER ETERNALLY)")
    
    # START THE GUI EVENT LOOP
    pony_window.mainloop()
    
    print("\nPROGRAM CLOSED. THE PONY IS FINALLY SILENT")

# THIS IS WHERE THE PROGRAM ACTUALLY STARTS RUNNING
# IF YOU RUN THIS FILE DIRECTLY IT CALLS THE MAIN FUNCTION
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nPROGRAM INTERRUPTED BY USER. GOODBYE YOU MAGNIFICENT BASTARD")
    except Exception as e:
        print(f"OH CRAP SOMETHING WENT WRONG: {e}")
        print("FIX YOUR CODE OR INSTALL THE DEPENDENCIES PROPERLY YOU GOOFBALL")
        import traceback
        traceback.print_exc()
    finally:
        # Ensure watchdog is stopped if program exits
        try:
            stop_watchdog()
        except:
            pass

# MADE BY YESDAE AND MAGNET.IS.TTS (MAGNET.IS.TTS MADE WATCHDOG)
# CONGRATULATIONS I MADE IT FUCKERS
# IM BETTER THEN ALL
# NO FALLBACK NEEDED
# ALL IN 12 GOES BABY
# NO EXCEPTIONS
# ZERO BULLSHITTING
# PURE MADNESS BUT REGULATED MADNESS THAT CAME OUT TO BE
# AMAZING WORK
# FUCKING FAILED WITH GRADIO HUNDREDS OF TIMES BEFOREHAND
# AND NEEDED VENV WHICH REQUIRED ME TO REINSTALL BASICALLY EVERYTHING
# BUT NOW IT WORKS, I FIGURED IT OUT AND GOT SUPPORT
# FIRE ASS CODE
# IF I REFINED IT YALL COULD USE IT IN ANOTHER MODULE LIKE:
# pony.init()
# pony.bounce = True
# pony.run()
# OR LIKE:
# pony("Class","Manageables","Seperates")
# SEPERATE THEM INTO CLASSES AND DIFFERENT VARIABLES FOR SLEEKER USAGE

# TODO: ADD MODULE FUNCTIONALITY LIKE
# boobaboosh.tts.init()
# [mycharacter] = boobaboosh.tts()
# [mycharacter].tts("Hello World")
# OR SOME RELIABLE SYNTAX LIKE THAT
# OR CREATE BOOBABOOSHLANG TO SUPPORT EVERYTHING IN ONE LANGUAGE
# WOULD BE SICK BUT WOULD TAKE LONGER UNFORTUNATELY
# FOR NOW YOU CAN GRAB VARIABLES, FUNCTIONS DIRECTLY FROM HERE
# FOR EXAMPLE: YOU CAB GRAB create_pony_image() OR bounce_pony()
# TO CREATE YOUR OWN PONY AND MAKE IT BOUNCE
# WHICH WOULD BE COOL, INDEED BUT IT IS UNRELIABLE, SLOW, AND NOT VERY USEFUL
# THATS WHY I PLAN ON ADDING FULL-ON MODULE FUNCTIONALITY RATHER THAN JUST GRABBING VARS AND FUNCS
# YOU COULD QUITE LITERALLY JUST GRAB OUR WHOLE FILE: import boobaboosh as pony OR LEAVE AS IS. 
# YOU'D HAVE TO SCRAPE BASICALLY EVERY VAR, IMPORT, AND FUNC IN HERE TO MAKE IT WORK THOUGH
# WHICH IS WHY MY IDEA IS GENERALLY BETTER, NO EXCEPTIONS OR EXCLUSIONS

# SOURCES:
# https://docs.pytorch.org/docs/stable/generated/torch.nn.Transformer.html
# https://docs.pytorch.org/docs/stable/index.html
# https://huggingface.co/docs/transformers/index
# https://pyttsx3.readthedocs.io/en/latest/
# https://docs.python.org/3/library/tkinter.html
# https://pillow.readthedocs.io/en/stable/
# https://stackoverflow.com/questions/41656176/how-to-make-a-tkinter-window
# https://stackoverflow.com/questions/2281850/transparent-background-in-a-tkinter-window
# https://stackoverflow.com/questions/9886274/how-to-make-a-tkinter-window-click-through
# https://stackoverflow.com/questions/459083/how-do-you-make-a-tkinter-window-transparent
# https://stackoverflow.com/questions/3940128/how-to-get-screen-width-and-height-in-python
# https://stackoverflow.com/questions/4789446/how-to-create-a-borderless-window-in-tkinter
# https://stackoverflow.com/questions/11518578/move-a-label-in-tkinter
# https://stackoverflow.com/questions/42147776/tkinter-move-label-up-and-down
# https://stackoverflow.com/questions/3701646/how-to-make-a-simple-bouncing-ball
# https://stackoverflow.com/questions/2068387/how-to-get-a-random-number-in-python
# https://stackoverflow.com/questions/32419510/python-threading-queue
# https://stackoverflow.com/questions/323972/is-there-any-way-to-check-if-a-thread-is-alive-in-python
# AND MOST IMPORTANTLY DOWNLOAD PYTHON HERE:
# https://www.python.org/downloads/
# AND PIP HERE:
# https://pip.pypa.io/en/stable/installation/
# AND INSTALL THE DEPENDENCIES WITH:
# pip install torch transformers pyttsx3 pillow
# IF YOU GET ERRORS TRY:
# pip install --upgrade pip
# pip install --upgrade setuptools
# pip install --upgrade wheel
# pip install torch transformers pyttsx3 pillow
# IF YOU STILL GET ERRORS TRY:
# pip install torch --index-url https://download.pytorch.org/whl/cpu
# pip install transformers pyttsx3 pillow
# pip install --upgrade pip setuptools wheel
# IF YOU STILL GET ERRORS THEN YOUR PC IS PROBABLY A POTATO
# OR YOU DIDNT INSTALL PYTHON/PIP PROPERLY
# OR YOU DIDNT COPY THE CODE PROPERLY
# OR YOU DIDNT RUN IT PROPERLY
# OR YOU DIDNT READ THE INSTRUCTIONS PROPERLY
# OR YOU DIDNT FOLLOW THE INSTRUCTIONS PROPERLY
# OKAY.. IM JUST RANTING NOW, YOU GET THE GIST
# CHECK OUT MY OTHER PROJECTS ON GITHUB:
# https://github.com/TwopTheCreator/Zamarine
# https://github.com/TwopTheCreator/gen2all
# https://github.com/TwopTheCreator/cling
# ANYWAY, ENJOY THE PONY AND SCREAM AT YOURSELF FOREVER
# PEACE OUT YOU LEGEND
# YESDAE 2025
# MAGNET.IS.TTS 2025
# OPEN SOURCE FOR ALL TO USE, MODIFY, AND DISTRIBUTE
# NO WARRANTIES, NO GUARANTEES, NO LIABILITY
# JUST PURE UNADULTERATED MADNESS
# I LOVE YOU ALL
# STAY SAFE, STAY AWESOME, STAY MAD
# BYE FOR NOW
# P.S. IF YOU WANT TO SUPPORT ME, CONTACT ME ON DISCORD: @quepile OR SOMETHING
# WOOHOO