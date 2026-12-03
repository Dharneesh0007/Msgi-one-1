/**
 * MSGI One — Reddit-Style Community Discussions Feed
 * Supports topic filtering, sorting (latest/popular/relevant), post & poll creation,
 * Gemini/deterministic AI post assist, up/downvoting, nested comments & replies, save & report.
 */

import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { api } from '@/lib/api';
import { Colors, Typography, Spacing, BorderRadius } from '@/constants/theme';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { EmptyState, StatusBadge } from '@/components/ui/DesignSystem';

export function CommunityDiscussionsView() {
  const [topics, setTopics] = useState<string[]>([]);
  const [selectedTopic, setSelectedTopic] = useState<string>('');
  const [sort, setSort] = useState<'latest' | 'popular' | 'relevant'>('latest');
  const [savedOnly, setSavedOnly] = useState(false);
  const [search, setSearch] = useState('');
  const [posts, setPosts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  // Composer state
  const [showComposer, setShowComposer] = useState(false);
  const [title, setTitle] = useState('');
  const [body, setBody] = useState('');
  const [postTopic, setPostTopic] = useState('Artificial Intelligence');
  const [postType, setPostType] = useState<'discussion' | 'question' | 'opportunity' | 'poll'>('discussion');
  const [pollOptionsCsv, setPollOptionsCsv] = useState('');
  const [aiTip, setAiTip] = useState<any | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Thread state
  const [activePostId, setActivePostId] = useState<string | null>(null);
  const [comments, setComments] = useState<any[]>([]);
  const [commentInput, setCommentInput] = useState('');
  const [replyToId, setReplyToId] = useState<string | null>(null);

  const loadFeed = useCallback(async () => {
    try {
      setLoading(true);
      const [tList, pList] = await Promise.all([
        api.getDiscussionTopics(),
        api.listDiscussionPosts({
          topic: selectedTopic || undefined,
          query: search.trim() || undefined,
          sort,
          saved_only: savedOnly,
        }),
      ]);
      setTopics(Array.isArray(tList) ? tList : []);
      setPosts(Array.isArray(pList) ? pList : []);
    } catch {
      setPosts([]);
    } finally {
      setLoading(false);
    }
  }, [selectedTopic, search, sort, savedOnly]);

  useEffect(() => {
    loadFeed();
  }, [loadFeed]);

  const handleAiAssist = async () => {
    if (!title.trim() && !body.trim()) return;
    try {
      const res = await api.aiAssistPost(title, body);
      setAiTip(res);
      if (res?.suggested_topic) setPostTopic(res.suggested_topic);
    } catch {
      // ignore
    }
  };

  const handleCreatePost = async () => {
    if (!title.trim() || !body.trim()) return;
    setSubmitting(true);
    try {
      const pollOptions =
        postType === 'poll'
          ? pollOptionsCsv
              .split(',')
              .map((s) => s.trim())
              .filter(Boolean)
          : [];
      const created = await api.createDiscussionPost({
        title: title.trim(),
        body: body.trim(),
        topic: postTopic,
        post_type: postType,
        poll_options: pollOptions,
      });
      setPosts((prev) => [created, ...prev]);
      setTitle('');
      setBody('');
      setPollOptionsCsv('');
      setAiTip(null);
      setShowComposer(false);
    } finally {
      setSubmitting(false);
    }
  };

  const handleVote = async (postId: string, dir: -1 | 0 | 1) => {
    const updated = await api.votePost(postId, dir);
    setPosts((prev) => prev.map((p) => (p.id === postId ? updated : p)));
  };

  const handlePollVote = async (postId: string, optionId: string) => {
    const updated = await api.votePoll(postId, optionId);
    setPosts((prev) => prev.map((p) => (p.id === postId ? updated : p)));
  };

  const handleToggleSave = async (postId: string) => {
    const updated = await api.toggleSavePost(postId);
    setPosts((prev) => prev.map((p) => (p.id === postId ? updated : p)));
  };

  const handleReport = async (postId: string) => {
    await api.reportPost(postId, 'Flagged by community member for moderator review');
  };

  const openComments = async (postId: string) => {
    if (activePostId === postId) {
      setActivePostId(null);
      return;
    }
    setActivePostId(postId);
    const detail = await api.getPostDetail(postId);
    setComments(detail?.comments || []);
  };

  const submitComment = async (postId: string) => {
    if (!commentInput.trim()) return;
    const cmt = await api.addPostComment(postId, commentInput.trim(), replyToId || undefined);
    setComments((prev) => [...prev, cmt]);
    setPosts((prev) =>
      prev.map((p) => (p.id === postId ? { ...p, comment_count: (p.comment_count || 0) + 1 } : p))
    );
    setCommentInput('');
    setReplyToId(null);
  };

  return (
    <View style={{ gap: Spacing.sm }}>
      {/* Controls */}
      <MSGIGlassCard>
        <View style={styles.topRow}>
          <TextInput
            style={[styles.input, { flex: 1, marginBottom: 0 }]}
            placeholder="Search discussions, questions, topics..."
            placeholderTextColor={Colors.textMuted}
            value={search}
            onChangeText={setSearch}
          />
          <TouchableOpacity style={styles.newPostBtn} onPress={() => setShowComposer(!showComposer)}>
            <Text style={styles.newPostBtnText}>{showComposer ? 'Close' : '+ New Post'}</Text>
          </TouchableOpacity>
        </View>

        <View style={styles.filterRow}>
          {(['latest', 'popular', 'relevant'] as const).map((s) => (
            <TouchableOpacity
              key={s}
              style={[styles.chip, sort === s && styles.chipActive]}
              onPress={() => setSort(s)}
            >
              <Text style={[styles.chipText, sort === s && styles.chipTextActive]}>{s.toUpperCase()}</Text>
            </TouchableOpacity>
          ))}
          <TouchableOpacity
            style={[styles.chip, savedOnly && styles.chipActive]}
            onPress={() => setSavedOnly(!savedOnly)}
          >
            <Text style={[styles.chipText, savedOnly && styles.chipTextActive]}>SAVED</Text>
          </TouchableOpacity>
        </View>

        <View style={styles.filterRow}>
          <TouchableOpacity
            style={[styles.chip, selectedTopic === '' && styles.chipActive]}
            onPress={() => setSelectedTopic('')}
          >
            <Text style={[styles.chipText, selectedTopic === '' && styles.chipTextActive]}>All Topics</Text>
          </TouchableOpacity>
          {topics.map((t) => (
            <TouchableOpacity
              key={t}
              style={[styles.chip, selectedTopic === t && styles.chipActive]}
              onPress={() => setSelectedTopic(t)}
            >
              <Text style={[styles.chipText, selectedTopic === t && styles.chipTextActive]}>{t}</Text>
            </TouchableOpacity>
          ))}
        </View>
      </MSGIGlassCard>

      {/* Post Composer */}
      {showComposer && (
        <MSGIGlassCard>
          <Text style={styles.sectionTitle}>Create Discussion Post</Text>
          <View style={styles.filterRow}>
            {(['discussion', 'question', 'opportunity', 'poll'] as const).map((pt) => (
              <TouchableOpacity
                key={pt}
                style={[styles.chip, postType === pt && styles.chipActive]}
                onPress={() => setPostType(pt)}
              >
                <Text style={[styles.chipText, postType === pt && styles.chipTextActive]}>{pt}</Text>
              </TouchableOpacity>
            ))}
          </View>
          <TextInput
            style={styles.input}
            placeholder="Post title..."
            placeholderTextColor={Colors.textMuted}
            value={title}
            onChangeText={setTitle}
          />
          <TextInput
            style={[styles.input, { minHeight: 80, textAlignVertical: 'top' }]}
            placeholder="Share details, code context, opportunity, or question..."
            placeholderTextColor={Colors.textMuted}
            multiline
            value={body}
            onChangeText={setBody}
          />
          {postType === 'poll' && (
            <TextInput
              style={styles.input}
              placeholder="Poll options (comma-separated, e.g. Option A, Option B)"
              placeholderTextColor={Colors.textMuted}
              value={pollOptionsCsv}
              onChangeText={setPollOptionsCsv}
            />
          )}
          {aiTip && (
            <View style={styles.aiTipBox}>
              <Text style={styles.aiTipText}>
                AI Topic: {aiTip.suggested_topic} • Tip: {aiTip.summary_or_suggestion}
              </Text>
              {aiTip.potential_duplicates?.length > 0 && (
                <Text style={styles.aiTipText}>
                  Similar post: {aiTip.potential_duplicates[0].title}
                </Text>
              )}
            </View>
          )}
          <View style={styles.topRow}>
            <TouchableOpacity style={styles.outlineBtn} onPress={handleAiAssist}>
              <Text style={styles.outlineBtnText}>AI Categorize & Check Duplicates</Text>
            </TouchableOpacity>
            <TouchableOpacity style={styles.newPostBtn} onPress={handleCreatePost} disabled={submitting}>
              <Text style={styles.newPostBtnText}>{submitting ? 'Posting...' : 'Publish Post'}</Text>
            </TouchableOpacity>
          </View>
        </MSGIGlassCard>
      )}

      {/* Feed */}
      {loading ? (
        <ActivityIndicator color={Colors.primary} style={{ marginTop: Spacing.md }} />
      ) : posts.length === 0 ? (
        <EmptyState title="No discussion posts found" description="Start a new thread or adjust your topic filter." />
      ) : (
        posts.map((post) => (
          <MSGIGlassCard key={post.id}>
            <View style={styles.postHeader}>
              <StatusBadge label={post.topic} tone="navy" />
              <StatusBadge label={post.post_type} tone="gold" />
              {String(post.author_name || '').includes('(Demo)') ? (
                <StatusBadge label="Demo" tone="muted" />
              ) : null}
            </View>
            <Text style={styles.postTitle}>{post.title}</Text>
            <Text style={styles.postMeta}>
              Posted by {post.author_name} ({post.author_role})
            </Text>
            <Text style={styles.postBody}>{post.body}</Text>

            {post.poll_options?.length > 0 && (
              <View style={{ gap: 6, marginVertical: Spacing.xs }}>
                {post.poll_options.map((opt: any) => (
                  <TouchableOpacity
                    key={opt.id}
                    style={[styles.pollOpt, opt.voted && styles.pollOptActive]}
                    onPress={() => handlePollVote(post.id, opt.id)}
                  >
                    <Text style={styles.pollOptText}>
                      {opt.label} ({opt.votes} votes)
                    </Text>
                  </TouchableOpacity>
                ))}
              </View>
            )}

            <View style={styles.postActions}>
              <TouchableOpacity
                style={styles.actionPill}
                onPress={() => handleVote(post.id, post.viewer_vote === 1 ? 0 : 1)}
              >
                <Text style={styles.actionText}>▲ {post.score}</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={styles.actionPill}
                onPress={() => handleVote(post.id, post.viewer_vote === -1 ? 0 : -1)}
              >
                <Text style={styles.actionText}>▼</Text>
              </TouchableOpacity>
              <TouchableOpacity style={styles.actionPill} onPress={() => openComments(post.id)}>
                <Text style={styles.actionText}>💬 {post.comment_count} Comments</Text>
              </TouchableOpacity>
              <TouchableOpacity style={styles.actionPill} onPress={() => handleToggleSave(post.id)}>
                <Text style={styles.actionText}>{post.is_saved ? '★ Saved' : '☆ Save'}</Text>
              </TouchableOpacity>
              <TouchableOpacity style={styles.actionPill} onPress={() => handleReport(post.id)}>
                <Text style={styles.actionText}>⚑ Report</Text>
              </TouchableOpacity>
            </View>

            {activePostId === post.id && (
              <View style={styles.commentsBox}>
                {comments.map((c) => (
                  <View
                    key={c.id}
                    style={[styles.commentItem, c.parent_comment_id && { marginLeft: 18 }]}
                  >
                    <Text style={styles.commentAuthor}>
                      {c.author_name} ({c.author_role})
                    </Text>
                    <Text style={styles.commentBody}>{c.body}</Text>
                    <TouchableOpacity onPress={() => setReplyToId(c.id)}>
                      <Text style={styles.replyLink}>Reply</Text>
                    </TouchableOpacity>
                  </View>
                ))}
                {replyToId && (
                  <Text style={styles.replyBanner}>Replying to comment • Tap Send or Clear</Text>
                )}
                <View style={styles.topRow}>
                  <TextInput
                    style={[styles.input, { flex: 1, marginBottom: 0 }]}
                    placeholder="Add a comment..."
                    placeholderTextColor={Colors.textMuted}
                    value={commentInput}
                    onChangeText={setCommentInput}
                  />
                  <TouchableOpacity style={styles.newPostBtn} onPress={() => submitComment(post.id)}>
                    <Text style={styles.newPostBtnText}>Send</Text>
                  </TouchableOpacity>
                </View>
              </View>
            )}
          </MSGIGlassCard>
        ))
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  topRow: { flexDirection: 'row', alignItems: 'center', gap: Spacing.xs },
  filterRow: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.xs, marginTop: Spacing.xs },
  chip: {
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: BorderRadius.full,
    borderWidth: 1,
    borderColor: Colors.border,
    backgroundColor: Colors.background,
  },
  chipActive: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  chipText: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary, fontWeight: '600' },
  chipTextActive: { color: '#FFFFFF' },
  sectionTitle: { fontSize: Typography.fontSize.lg, fontWeight: "700", color: Colors.primary, marginBottom: Spacing.xs },
  input: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.sm,
    paddingVertical: 8,
    marginBottom: Spacing.xs,
    fontSize: Typography.fontSize.sm,
  },
  newPostBtn: {
    backgroundColor: Colors.accent,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.md,
    paddingVertical: 9,
  },
  newPostBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.primary },
  outlineBtn: {
    borderWidth: 1,
    borderColor: Colors.primary,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.sm,
    paddingVertical: 8,
  },
  outlineBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.primary },
  aiTipBox: {
    backgroundColor: '#EBF2FA',
    padding: Spacing.sm,
    borderRadius: BorderRadius.sm,
    marginBottom: Spacing.xs,
  },
  aiTipText: { fontSize: Typography.fontSize.xs, color: Colors.primary },
  postHeader: { flexDirection: 'row', gap: Spacing.xs, marginBottom: 4 },
  postTitle: { fontSize: Typography.fontSize.lg, fontWeight: "700", color: Colors.primary, marginBottom: 2 },
  postMeta: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary, marginBottom: 6 },
  postBody: { fontSize: Typography.fontSize.sm, color: Colors.text, lineHeight: 20, marginBottom: Spacing.xs },
  pollOpt: {
    padding: 8,
    borderRadius: BorderRadius.sm,
    borderWidth: 1,
    borderColor: Colors.border,
    backgroundColor: Colors.background,
  },
  pollOptActive: { borderColor: Colors.primary, backgroundColor: '#EBF2FA' },
  pollOptText: { fontSize: Typography.fontSize.xs, fontWeight: '600', color: Colors.primary },
  postActions: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.xs, marginTop: Spacing.xs },
  actionPill: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  actionText: { fontSize: Typography.fontSize.xs, fontWeight: '600', color: Colors.primary },
  commentsBox: {
    marginTop: Spacing.sm,
    paddingTop: Spacing.sm,
    borderTopWidth: 1,
    borderTopColor: Colors.border,
    gap: Spacing.xs,
  },
  commentItem: {
    backgroundColor: Colors.background,
    padding: Spacing.sm,
    borderRadius: BorderRadius.sm,
    borderLeftWidth: 3,
    borderLeftColor: Colors.accent,
  },
  commentAuthor: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.primary },
  commentBody: { fontSize: Typography.fontSize.sm, color: Colors.text, marginVertical: 2 },
  replyLink: { fontSize: Typography.fontSize.xs, color: Colors.primary, fontWeight: '700' },
  replyBanner: { fontSize: Typography.fontSize.xs, color: Colors.accent, fontWeight: '700' },
});
