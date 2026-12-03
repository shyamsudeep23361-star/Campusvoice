-- Non-destructive migration for student_profiles
-- Run this in the Supabase SQL Editor before testing student registration.

CREATE TABLE IF NOT EXISTS public.student_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    firebase_uid TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    usn TEXT NOT NULL UNIQUE,
    phone_number TEXT NOT NULL,
    department TEXT NOT NULL CHECK (
        department IN (
            'CSE',
            'CSDS',
            'CS(ICB)',
            'CSD',
            'ISE',
            'AIML',
            'MECH',
            'CIVIL',
            'AGRI',
            'ECE'
        )
    ),
    email TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_student_profiles_firebase_uid
    ON public.student_profiles (firebase_uid);

CREATE INDEX IF NOT EXISTS idx_student_profiles_usn
    ON public.student_profiles (usn);

ALTER TABLE public.student_profiles ENABLE ROW LEVEL SECURITY;

-- Note: The Flask backend uses SUPABASE_SERVICE_ROLE_KEY, which bypasses RLS.
-- Ownership and authorization are enforced in Flask via verified Firebase ID tokens.
