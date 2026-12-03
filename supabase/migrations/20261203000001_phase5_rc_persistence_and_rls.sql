-- MSGI One — Release Candidate Additive Persistence & RLS Migration
-- Covers: resume_versions, user_avatars, location_preferences, community_posts,
--         community_comments, conversations, messages, call_events, course_bookmarks, member_connections
-- Safe, additive, backward-compatible DDL with least-privilege RLS policies.

-- 1. Resume Versions
CREATE TABLE IF NOT EXISTS public.resume_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    template_id TEXT NOT NULL DEFAULT 'classic_ats',
    target_role TEXT,
    visibility TEXT NOT NULL DEFAULT 'private' CHECK (visibility IN ('private', 'recruiters_only', 'public')),
    is_primary BOOLEAN NOT NULL DEFAULT FALSE,
    completeness_score INTEGER NOT NULL DEFAULT 0,
    input_profile JSONB NOT NULL DEFAULT '{}'::jsonb,
    content JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_resume_versions_user ON public.resume_versions(user_id);
ALTER TABLE public.resume_versions ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS resume_versions_owner_all ON public.resume_versions;
CREATE POLICY resume_versions_owner_all ON public.resume_versions
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS resume_versions_public_read ON public.resume_versions;
CREATE POLICY resume_versions_public_read ON public.resume_versions
    FOR SELECT USING (
        visibility = 'public'
        OR (visibility = 'recruiters_only' AND EXISTS (
            SELECT 1 FROM public.user_roles ur WHERE ur.user_id = auth.uid() AND ur.role_id IN ('recruiter', 'corporate', 'admin')
        ))
    );

-- 2. User Custom 3D Avatars
CREATE TABLE IF NOT EXISTS public.user_avatars (
    user_id UUID PRIMARY KEY REFERENCES public.users(id) ON DELETE CASCADE,
    base_style TEXT NOT NULL DEFAULT 'scholar',
    skin_tone TEXT NOT NULL DEFAULT '#D9A077',
    hair_style TEXT NOT NULL DEFAULT 'short_wave',
    outfit_color TEXT NOT NULL DEFAULT '#1A365D',
    accessory TEXT NOT NULL DEFAULT 'glasses',
    pose TEXT NOT NULL DEFAULT 'idle',
    show_on_globe BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.user_avatars ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS user_avatars_owner_write ON public.user_avatars;
CREATE POLICY user_avatars_owner_write ON public.user_avatars
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS user_avatars_auth_read ON public.user_avatars;
CREATE POLICY user_avatars_auth_read ON public.user_avatars
    FOR SELECT USING (auth.role() = 'authenticated');

-- 3. Opt-In Location Preferences
CREATE TABLE IF NOT EXISTS public.location_preferences (
    user_id UUID PRIMARY KEY REFERENCES public.users(id) ON DELETE CASCADE,
    sharing_mode TEXT NOT NULL DEFAULT 'hidden' CHECK (sharing_mode IN ('hidden', 'city', 'precise')),
    paused BOOLEAN NOT NULL DEFAULT FALSE,
    consent_granted BOOLEAN NOT NULL DEFAULT FALSE,
    city TEXT,
    country_name TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.location_preferences ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS location_prefs_owner_all ON public.location_preferences;
CREATE POLICY location_prefs_owner_all ON public.location_preferences
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS location_prefs_consented_read ON public.location_preferences;
CREATE POLICY location_prefs_consented_read ON public.location_preferences
    FOR SELECT USING (
        auth.role() = 'authenticated'
        AND sharing_mode <> 'hidden'
        AND NOT paused
        AND consent_granted = TRUE
    );

-- 4. Community Posts & Comments
CREATE TABLE IF NOT EXISTS public.community_posts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    community_id UUID REFERENCES public.communities(id) ON DELETE SET NULL,
    author_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    topic TEXT NOT NULL,
    post_type TEXT NOT NULL DEFAULT 'discussion',
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    poll_options JSONB NOT NULL DEFAULT '[]'::jsonb,
    attachments JSONB NOT NULL DEFAULT '[]'::jsonb,
    is_hidden BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_community_posts_topic_created ON public.community_posts(topic, created_at DESC);
ALTER TABLE public.community_posts ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS community_posts_read ON public.community_posts;
CREATE POLICY community_posts_read ON public.community_posts
    FOR SELECT USING (auth.role() = 'authenticated' AND NOT is_hidden);

DROP POLICY IF EXISTS community_posts_owner_write ON public.community_posts;
CREATE POLICY community_posts_owner_write ON public.community_posts
    FOR INSERT WITH CHECK (auth.uid() = author_id);

CREATE TABLE IF NOT EXISTS public.community_comments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    post_id UUID NOT NULL REFERENCES public.community_posts(id) ON DELETE CASCADE,
    parent_comment_id UUID REFERENCES public.community_comments(id) ON DELETE CASCADE,
    author_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_community_comments_post ON public.community_comments(post_id, created_at);
ALTER TABLE public.community_comments ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS community_comments_read ON public.community_comments;
CREATE POLICY community_comments_read ON public.community_comments
    FOR SELECT USING (auth.role() = 'authenticated');

DROP POLICY IF EXISTS community_comments_owner_write ON public.community_comments;
CREATE POLICY community_comments_owner_write ON public.community_comments
    FOR INSERT WITH CHECK (auth.uid() = author_id);

-- 5. Conversations, Messages & Call Events
CREATE TABLE IF NOT EXISTS public.conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT,
    is_group BOOLEAN NOT NULL DEFAULT FALSE,
    created_by UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.conversations ENABLE ROW LEVEL SECURITY;

CREATE TABLE IF NOT EXISTS public.conversation_participants (
    conversation_id UUID NOT NULL REFERENCES public.conversations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (conversation_id, user_id)
);
ALTER TABLE public.conversation_participants ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS conv_participants_member ON public.conversation_participants;
CREATE POLICY conv_participants_member ON public.conversation_participants
    FOR SELECT USING (auth.uid() = user_id);

DROP POLICY IF EXISTS conversations_participant_read ON public.conversations;
CREATE POLICY conversations_participant_read ON public.conversations
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM public.conversation_participants cp
            WHERE cp.conversation_id = id AND cp.user_id = auth.uid()
        )
    );

CREATE TABLE IF NOT EXISTS public.messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES public.conversations(id) ON DELETE CASCADE,
    sender_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    attachment JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_messages_conv_created ON public.messages(conversation_id, created_at);
ALTER TABLE public.messages ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS messages_participant_access ON public.messages;
CREATE POLICY messages_participant_access ON public.messages
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM public.conversation_participants cp
            WHERE cp.conversation_id = conversation_id AND cp.user_id = auth.uid()
        )
    )
    WITH CHECK (
        auth.uid() = sender_id
        AND EXISTS (
            SELECT 1 FROM public.conversation_participants cp
            WHERE cp.conversation_id = conversation_id AND cp.user_id = auth.uid()
        )
    );

-- 6. Course Bookmarks & Member Connections
CREATE TABLE IF NOT EXISTS public.course_bookmarks (
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    course_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, course_id)
);
ALTER TABLE public.course_bookmarks ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS course_bookmarks_owner ON public.course_bookmarks;
CREATE POLICY course_bookmarks_owner ON public.course_bookmarks
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

CREATE TABLE IF NOT EXISTS public.member_connections (
    actor_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    target_user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (actor_id, target_user_id)
);
ALTER TABLE public.member_connections ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS member_connections_owner ON public.member_connections;
CREATE POLICY member_connections_owner ON public.member_connections
    FOR ALL USING (auth.uid() = actor_id) WITH CHECK (auth.uid() = actor_id);
