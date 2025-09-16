#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
from pathlib import Path

def fix_all_router_files():
    router_dir = Path("L_GATEWAY/api_gateway/src/routers")
    
    if not router_dir.exists():
        print("Router directory not found")
        return
        
    router_files = list(router_dir.glob("*.py"))
    fixed_count = 0
    
    for router_file in router_files:
        try:
            with open(router_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Fix the specific docstring error
            if '""""""' in content:
                fixed_content = content.replace('""""""', '"""')
                
                with open(router_file, 'w', encoding='utf-8') as f:
                    f.write(fixed_content)
                    
                print(f"Fixed: {router_file.name}")
                fixed_count += 1
            else:
                print(f"OK: {router_file.name}")
                
        except Exception as e:
            print(f"Error fixing {router_file.name}: {e}")
    
    print(f"\nTotal files fixed: {fixed_count}")

if __name__ == "__main__":
    fix_all_router_files()