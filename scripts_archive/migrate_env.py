import os
import sys

def migrate_env():
    """
    Migrates an old .env file format to the new format with DEV and PROD prefixes.
    It preserves the old ORACLE_* settings as the new PROD_* settings.
    """
    env_file_path = '.env'
    if not os.path.exists(env_file_path):
        print(f"INFO: '{env_file_path}' file not found. Nothing to migrate.", file=sys.stderr)
        return

    # Read existing .env file
    env_vars = {}
    try:
        with open(env_file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    except Exception as e:
        print(f"ERROR: Failed to read '{env_file_path}': {e}", file=sys.stderr)
        sys.exit(1)


    # If new keys already exist, do nothing.
    if 'DB_ENVIRONMENT' in env_vars and 'PROD_ORACLE_USER' in env_vars:
        print("INFO: New settings format already seems to exist. Migration is likely not needed.", file=sys.stderr)
        return

    print("INFO: Old settings format found. Migrating to new format...", file=sys.stderr)

    # Preserve old values, assuming they were for Production
    old_user = env_vars.get('ORACLE_USER')
    old_password = env_vars.get('ORACLE_PASSWORD')
    old_dsn = env_vars.get('ORACLE_DSN')

    # Create a new dictionary for the updated .env structure
    new_env_vars = {}

    # 1. Add new DB structure
    new_env_vars['DB_ENVIRONMENT'] = 'DEV'
    new_env_vars['DEV_ORACLE_USER'] = 'system'
    new_env_vars['DEV_ORACLE_PASSWORD'] = 'oracle'
    new_env_vars['DEV_ORACLE_DSN'] = 'oracle:1521/XE'
    new_env_vars['PROD_ORACLE_USER'] = old_user if old_user else ''
    new_env_vars['PROD_ORACLE_PASSWORD'] = old_password if old_password else ''
    new_env_vars['PROD_ORACLE_DSN'] = old_dsn if old_dsn else ''

    # 2. Copy over all other existing variables
    for key, value in env_vars.items():
        # Add keys that are not the old oracle keys
        if key not in ['ORACLE_USER', 'ORACLE_PASSWORD', 'ORACLE_DSN']:
            new_env_vars[key] = value

    # Write the new .env file
    try:
        with open(env_file_path, 'w', encoding='utf-8') as f:
            for key, value in new_env_vars.items():
                if value is not None:
                    f.write(f"{key}={value}\n")
        print(f"SUCCESS: Successfully migrated '{env_file_path}' to the new format.", file=sys.stdout)
        print("INFO: Old settings have been preserved as 'Production' settings.", file=sys.stdout)
    except Exception as e:
        print(f"ERROR: Failed to write updates to '{env_file_path}': {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    migrate_env()
