# -*- coding: utf-8 -*-
"""
任务：单词统计
选项：A
姓名：董俊豪
学号：2550205112
班级：信息工程1班
日期：2026年6月24日
"""

def count_words(file_path):
    """
    统计文本文件中每个单词出现的次数
    功能：读取文本文件，统计每个单词出现次数，返回按频次降序排列的字典
    要求：不区分大小写，忽略标点符号，处理文件不存在的情况
    """
    import re
    
    try:
        # 打开文件并读取内容
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # 统一转为小写
        text = text.lower()
        
        # 用正则表达式提取单词（只保留字母）
        words = re.findall(r'\b[a-z]+\b', text)
        
        # 统计每个单词出现的次数
        word_count = {}
        for word in words:
            if word in word_count:
                word_count[word] += 1
            else:
                word_count[word] = 1
        
        # 按频次降序排序
        sorted_words = dict(sorted(word_count.items(), key=lambda x: x[1], reverse=True))
        
        return sorted_words
    
    except FileNotFoundError:
        print(f"错误：文件 '{file_path}' 不存在")
        return None
    except Exception as e:
        print(f"发生错误：{e}")
        return None


def print_top_words(word_count, top_n=10):
    """输出前N个高频词"""
    if not word_count:
        return
    
    print(f"\n===== 前{top_n}个高频词 =====")
    print(f"{'排名':<6}{'单词':<15}{'出现次数'}")
    print("-" * 30)
    
    for i, (word, count) in enumerate(list(word_count.items())[:top_n], 1):
        print(f"{i:<6}{word:<15}{count}")


def main():
    """主函数"""
    print("=" * 50)
    print("      单词统计工具")
    print("=" * 50)
    
    # 先创建一个测试文件
    test_file = "sample.txt"
    test_content = """
The quick brown fox jumps over the lazy dog.
The dog barks, the fox runs away.
A quick brown dog is better than a lazy fox.
Python is great, Python is fun, I love Python!
Hello world, hello Python, hello everyone.
"""
    
    # 写入测试文件
    with open(test_file, 'w', encoding='utf-8') as f:
        f.write(test_content)
    print(f"已创建测试文件: {test_file}")
    
    # 统计单词
    result = count_words(test_file)
    
    if result:
        print(f"\n统计完成！共找到 {len(result)} 个不同的单词")
        print_top_words(result, 10)
        
        # 显示所有单词
        print("\n===== 所有单词统计 =====")
        for word, count in result.items():
            print(f"  {word}: {count}")
    
    print("\n" + "=" * 50)


if __name__ == "__main__":
    main()
