# storage.py
# 全局用户存储 - 简化版本
user_storage = {}

def add_user(user_id, user_data):
    """添加或更新用户信息"""
    user_storage[user_id] = user_data

def get_user(user_id):
    """获取特定用户信息"""
    return user_storage.get(user_id)

def get_all_users():
    return user_storage

def delete_user(user_id):
    if user_id in user_storage:
        del user_storage[user_id]
        return True
    return False
