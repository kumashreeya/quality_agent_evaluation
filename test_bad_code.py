"""
TEST FILE: Deliberately bad Python code to test all 16 metric runners.
Each section triggers specific metrics.
"""

import os
import sys
import json
import pickle
import subprocess
import hashlib

API_KEY = "sk-1234567890abcdef1234567890abcdef"
DB_PASSWORD = "super_secret_password_123"

def unused_helper():
    return 42

def process_data(data, mode, flag, option, level, strict):
    result = []
    if data:
        for item in data:
            if isinstance(item, dict):
                if "key" in item:
                    if item["key"] > 0:
                        if mode == "fast":
                            if flag:
                                if option == 1:
                                    if level > 5:
                                        if strict:
                                            result.append(item["key"] * 2)
                                        else:
                                            result.append(item["key"])
                                    else:
                                        result.append(0)
                                elif option == 2:
                                    result.append(item["key"] + 1)
                                else:
                                    result.append(item["key"] - 1)
                            else:
                                result.append(item["key"])
                        elif mode == "slow":
                            for i in range(level):
                                if i % 2 == 0:
                                    result.append(item["key"] + i)
                                else:
                                    result.append(item["key"] - i)
                        else:
                            result.append(None)
                    else:
                        result.append(-1)
                else:
                    result.append(0)
            elif isinstance(item, list):
                for sub in item:
                    if sub > 0:
                        result.append(sub)
                    elif sub == 0:
                        continue
                    else:
                        result.append(abs(sub))
            else:
                result.append(item)
    return result

x=1;y=2;z=3
def badlyNamedFunction( a,b,c ):
    import  re
    l = [1,2,3]
    return a+b+c

def add_numbers(a: int, b: int) -> int:
    return a + b

result: int = add_numbers("hello", "world")

def mutable_default(items=[]):
    items.append(1)
    return items

def bare_except():
    try:
        x = 1 / 0
    except:
        pass

def unsafe_deserialize(data):
    return pickle.loads(data)

def run_command(user_input):
    os.system(user_input)
    subprocess.call(user_input, shell=True)

def weak_hash(password):
    return hashlib.md5(password.encode()).hexdigest()

def get_user(db, username):
    query = "SELECT * FROM users WHERE name = '" + username + "'"
    return db.execute(query)

def calculate_area_v1(width, height):
    if width <= 0:
        return 0
    if height <= 0:
        return 0
    area = width * height
    return area

def calculate_area_v2(width, height):
    if width <= 0:
        return 0
    if height <= 0:
        return 0
    area = width * height
    return area

def no_docs_function_a(x):
    return x * 2

def no_docs_function_b(x, y):
    return x + y

def no_docs_function_c(data):
    return len(data)

class UndocumentedClass:
    def method_a(self):
        pass
    def method_b(self):
        pass
