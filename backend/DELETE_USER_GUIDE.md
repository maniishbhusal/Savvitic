# Delete User Management Command

## Overview

The `delete_user` command allows you to permanently delete a user and all their associated data from the database.

## Usage

### Basic Usage (with confirmation prompt)

```bash
python manage.py delete_user <username>
```

**Example:**
```bash
python manage.py delete_user Clean-Reply-2934
```

This will:
1. Show user information
2. Show subscription details
3. Show count of associated data (posts, reminders, tags)
4. Ask for confirmation (must type the username exactly)
5. Delete the user and all data if confirmed

### Skip Confirmation (use with caution!)

```bash
python manage.py delete_user <username> --force
```

**Example:**
```bash
python manage.py delete_user testuser --force
```

This will delete the user immediately without confirmation.

## What Gets Deleted

When you delete a user, the following data is **permanently removed**:

1. **User Account**
   - Username
   - Email
   - Password hash
   - Reddit OAuth credentials
   - Email verification status
   - All user profile data

2. **Subscription**
   - Tier information (FREE/PREMIUM)
   - DodoPayments customer ID
   - DodoPayments subscription ID
   - Usage statistics

3. **Posts**
   - All saved Reddit posts
   - Post metadata (title, content, URL, etc.)
   - Post notes

4. **Reminders**
   - All reminders (active and inactive)
   - Scheduled Celery tasks (automatically revoked)

5. **Tags**
   - All user-created tags
   - Tag associations with posts

## Example Output

```
============================================================
DELETE USER: Clean-Reply-2934
============================================================
User Information:
  Username: Clean-Reply-2934
  Email: user@example.com
  Email Verified: True
  Reddit ID: abc123xyz
  Date Joined: 2025-11-16 09:40:50

Subscription:
  Tier: FREE
  Status: ACTIVE
  DodoPayments Customer ID: test_customer_id
  DodoPayments Subscription ID: (none)

Associated Data:
  Posts: 150
  Reminders: 5
  Tags: 3

WARNING: This action is IRREVERSIBLE!
All user data including posts, reminders, tags, and subscription will be permanently deleted.

Type the username to confirm deletion: Clean-Reply-2934

============================================================
SUCCESS: User deleted successfully!
============================================================
Deleted:
  User: Clean-Reply-2934
  Posts: 150
  Reminders: 5
  Tags: 3
  Subscription: 1

============================================================
User "Clean-Reply-2934" and all associated data have been permanently deleted.
============================================================
```

## Safety Features

1. **Confirmation Required**: By default, you must type the exact username to confirm deletion
2. **Preview**: Shows all data that will be deleted before confirmation
3. **Transaction**: Uses database transaction to ensure all-or-nothing deletion
4. **Error Handling**: Rolls back if any error occurs during deletion

## Common Use Cases

### 1. Delete Test User After Testing

```bash
python manage.py delete_user testuser123 --force
```

### 2. Clean Up Demo Accounts

```bash
python manage.py delete_user demo-user
# Type "demo-user" when prompted
```

### 3. Remove User on Request (GDPR Compliance)

```bash
python manage.py delete_user john.doe
# Review data carefully
# Type "john.doe" to confirm deletion
```

## Error Handling

### User Not Found

```bash
python manage.py delete_user nonexistent
```

Output:
```
CommandError: User "nonexistent" does not exist
```

### Wrong Confirmation

```bash
python manage.py delete_user realuser
Type the username to confirm deletion: wrongname
```

Output:
```
Deletion cancelled (username mismatch)
```

## Important Notes

⚠️ **WARNING**: This action is **IRREVERSIBLE**!

- Once a user is deleted, they cannot be recovered
- All data is permanently removed from the database
- Celery tasks for reminders are automatically revoked
- DodoPayments subscriptions should be cancelled separately (this only deletes local data)

## Best Practices

1. **Always review the data** before confirming deletion
2. **Use --force only in scripts** or when you're absolutely certain
3. **Backup database** before deleting important users
4. **Check DodoPayments** if user has active subscription
5. **Document deletions** for audit trails (GDPR compliance)

## For Fresh Testing

To start fresh with a new signup:

```bash
# Delete old test user
python manage.py delete_user old-test-user --force

# Now you can signup again with the same username or email
# Go to: http://localhost:8080/
# Click "Connect Reddit" to create new account
```

## Integration with Testing

Use this command in your testing workflow:

```bash
# 1. Test downgrade feature
python manage.py test_downgrade myuser --create-data --force

# 2. Verify in browser
# - Check Dashboard for warning banners
# - Check Reminders for grayed out inactive reminders

# 3. Clean up test data
python manage.py delete_user myuser --force

# 4. Ready for next test!
```

## Technical Details

**Database Cascade**:
- Django's `CASCADE` delete ensures all related objects are removed
- Foreign key relationships are properly handled
- No orphaned records left in database

**Transaction Safety**:
- All deletions happen in a single transaction
- If any error occurs, entire operation rolls back
- Database remains in consistent state

**Models Affected**:
- `User` (authentication/models.py)
- `UserSubscription` (subscriptions/models.py)
- `SavedPost` (posts/models.py)
- `Reminder` (reminders/models.py)
- `Tag` (tags/models.py)
