/**
 * MSGI One — Authentication and Authorization Context
 * Manages Supabase Auth session, JWT token state, profile synchronization,
 * and server-verified RBAC role states.
 */

import React, { createContext, useCallback, useContext, useEffect, useState, useMemo } from 'react';
import { Session, User } from '@supabase/supabase-js';
import { supabase, isSupabaseConfigured, isDemoAuthEnabled, getDevSession, setDevSession, clearDevSession } from '../lib/supabase';
import { api } from '../lib/api';
import { UserOnboardingRequest, UserProfileResponse, UserRole } from '../types/auth';

export type DemoAccountRole = 'student' | 'alumni' | 'admin';

function formatAuthError(err: any, fallback: string): string {
  const raw = (err?.message || '').trim();
  const lower = raw.toLowerCase();
  if (lower === 'failed to fetch' || lower.includes('network request failed') || lower.includes('network communication error')) {
    return 'Unable to reach the authentication service. Please check your connection and ensure the API server is running.';
  }
  if (lower.includes('email not confirmed')) {
    return 'Please confirm your email address using the verification link sent to your inbox before signing in.';
  }
  if (lower.includes('invalid login credentials')) {
    return 'Invalid email or password. Please verify your credentials and try again.';
  }
  return raw || fallback;
}

interface AuthContextType {
  session: Session | null;
  authUser: User | null;
  user: UserProfileResponse | null;
  primaryRole: UserRole | 'guest';
  activeRole: UserRole | 'guest';
  roles: UserRole[];
  switchRole: (role: UserRole) => void;
  isLoading: boolean;
  isAuthenticated: boolean;
  isProfileComplete: boolean;
  error: string | null;
  signIn: (email: string, password: string, expectedRole?: DemoAccountRole) => Promise<void>;
  signInWithDemo: (role: DemoAccountRole) => Promise<void>;
  signUp: (email: string, password: string, requestedRole: string, fullName?: string) => Promise<{ sessionEstablished: boolean; emailConfirmationRequired: boolean }>;
  signOut: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  completeProfile: (
    firstName: string,
    lastName: string,
    department?: string,
    extra?: Partial<UserOnboardingRequest>
  ) => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [authUser, setAuthUser] = useState<User | null>(null);
  const [user, setUser] = useState<UserProfileResponse | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedRole, setSelectedRole] = useState<UserRole | null>(null);

  const fetchProfile = useCallback(async (currentSession?: Session | null): Promise<UserProfileResponse | null> => {
    let activeToken = currentSession?.access_token;
    if (!activeToken && isSupabaseConfigured) {
      const { data } = await supabase.auth.getSession();
      activeToken = data.session?.access_token;
    }
    if (!activeToken) {
      setUser(null);
      return null;
    }

    try {
      const profile = await api.getMyProfile();
      setUser(profile);
      return profile;
    } catch (err: any) {
      console.warn('[AuthProvider] Failed to fetch server profile:', err.message);
      // Fallback synthetic profile for offline/dev state
      if (currentSession?.user) {
        const fallbackProfile: UserProfileResponse = {
          id: currentSession.user.id,
          email: currentSession.user.email || '',
          first_name: currentSession.user.user_metadata?.first_name || null,
          last_name: currentSession.user.user_metadata?.last_name || null,
          is_verified: false,
          is_active: true,
          roles: ['student'],
          preferences: {
            theme: 'system',
            push_notifications_enabled: true,
            email_digests_enabled: true,
          },
          is_profile_complete: Boolean(
            currentSession.user.user_metadata?.first_name && currentSession.user.user_metadata?.last_name
          ),
        };
        setUser(fallbackProfile);
        return fallbackProfile;
      }
      return null;
    }
  }, []);

  useEffect(() => {
    let isMounted = true;

    async function initializeAuth() {
      try {
        setIsLoading(true);
        if (!isSupabaseConfigured) {
          const devSession = await getDevSession();
          if (isMounted) {
            setSession(devSession as Session | null);
            setAuthUser((devSession?.user as User) ?? null);
            if (devSession) {
              await fetchProfile(devSession as Session);
            }
          }
          return;
        }

        const { data: { session: initialSession }, error: sessionError } = await supabase.auth.getSession();

        if (sessionError) {
          console.error('[AuthProvider] Error restoring session:', sessionError.message);
        }

        if (isMounted) {
          setSession(initialSession);
          setAuthUser(initialSession?.user ?? null);
          if (initialSession) {
            await fetchProfile(initialSession);
          }
        }
      } catch (err: any) {
        console.error('[AuthProvider] Initialization failed:', err);
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    }

    initializeAuth();

    if (!isSupabaseConfigured) {
      return () => {
        isMounted = false;
      };
    }

    const { data: authListener } = supabase.auth.onAuthStateChange(async (event, newSession) => {
      if (!isMounted) return;

      setSession(newSession);
      setAuthUser(newSession?.user ?? null);

      if (event === 'SIGNED_IN' || event === 'TOKEN_REFRESHED') {
        if (newSession) {
          await fetchProfile(newSession);
        }
      } else if (event === 'SIGNED_OUT') {
        setUser(null);
      }
    });

    return () => {
      isMounted = false;
      authListener.subscription.unsubscribe();
    };
  }, [fetchProfile]);

  const signIn = async (email: string, password: string, expectedRole?: DemoAccountRole) => {
    setError(null);
    setIsLoading(true);
    try {
      if (!isSupabaseConfigured) {
        const devSession = await api.post<any>('/api/v1/auth/dev-login', {
          email: email.trim().toLowerCase(),
          password,
        });
        await setDevSession(devSession);
        setSession(devSession as Session);
        setAuthUser(devSession.user as User);
        await fetchProfile(devSession as Session);
        return;
      }

      const { data, error: signInError } = await supabase.auth.signInWithPassword({
        email: email.trim().toLowerCase(),
        password,
      });

      if (signInError) throw signInError;
      if (data.session) {
        const profile = await fetchProfile(data.session);
        if (expectedRole === 'admin' && (!profile || !profile.roles.includes('admin'))) {
          await supabase.auth.signOut({ scope: 'local' });
          setSession(null);
          setAuthUser(null);
          setUser(null);
          throw new Error('Access denied: this account does not hold server-verified administrator privileges.');
        }
        if (expectedRole === 'alumni' && (!profile || !profile.roles.includes('alumni'))) {
          await supabase.auth.signOut({ scope: 'local' });
          setSession(null);
          setAuthUser(null);
          setUser(null);
          throw new Error('This account does not hold a verified Alumni role yet. Please use Student Login or await verification.');
        }
        setSession(data.session);
        setAuthUser(data.user);
      }
    } catch (err: any) {
      const msg = formatAuthError(err, 'Failed to sign in. Please check your credentials.');
      setError(msg);
      throw new Error(msg);
    } finally {
      setIsLoading(false);
    }
  };

  const signInWithDemo = async (role: DemoAccountRole) => {
    if (!isDemoAuthEnabled) {
      const msg = 'Synthetic demo login is disabled in this environment.';
      setError(msg);
      throw new Error(msg);
    }
    setError(null);
    setIsLoading(true);
    try {
      const demoSession = await api.post<any>('/api/v1/auth/demo-login', { role });
      if (isSupabaseConfigured && demoSession?.access_token && demoSession?.refresh_token) {
        const { data, error: sessionErr } = await supabase.auth.setSession({
          access_token: demoSession.access_token,
          refresh_token: demoSession.refresh_token,
        });
        if (sessionErr) throw sessionErr;
        if (data.session) {
          setSession(data.session);
          setAuthUser(data.user);
          await fetchProfile(data.session);
          return;
        }
      }
      await setDevSession(demoSession);
      setSession(demoSession as Session);
      setAuthUser(demoSession.user as User);
      await fetchProfile(demoSession as Session);
    } catch (err: any) {
      const msg = formatAuthError(err, 'Failed to sign in with synthetic demo account.');
      setError(msg);
      throw new Error(msg);
    } finally {
      setIsLoading(false);
    }
  };

  const signUp = async (email: string, password: string, requestedRole: string, fullName?: string) => {
    setError(null);
    setIsLoading(true);
    const trimmedName = (fullName || '').trim();
    const nameParts = trimmedName ? trimmedName.split(/\s+/) : [];
    const firstName = nameParts[0] || undefined;
    const lastName = nameParts.length > 1 ? nameParts.slice(1).join(' ') : undefined;
    try {
      if (!isSupabaseConfigured) {
        const devSession = await api.post<any>('/api/v1/auth/dev-register', {
          email: email.trim().toLowerCase(),
          password,
          requested_role: requestedRole,
          full_name: trimmedName || undefined,
        });
        await setDevSession(devSession);
        setSession(devSession as Session);
        setAuthUser(devSession.user as User);
        await fetchProfile(devSession as Session);
        return { sessionEstablished: true, emailConfirmationRequired: false };
      }

      const { data, error: signUpError } = await supabase.auth.signUp({
        email: email.trim().toLowerCase(),
        password,
        options: {
          data: {
            requested_role: requestedRole,
            ...(firstName ? { first_name: firstName } : {}),
            ...(lastName ? { last_name: lastName } : {}),
          },
        },
      });

      if (signUpError) throw signUpError;
      if (data.user && Array.isArray((data.user as any).identities) && (data.user as any).identities.length === 0) {
        throw new Error('If this email is eligible, a confirmation link has been sent, or please sign in with your existing account.');
      }
      if (data.session) {
        setSession(data.session);
        setAuthUser(data.user);
        try {
          const bootstrapped = await api.post<UserProfileResponse>('/api/v1/auth/bootstrap');
          setUser(bootstrapped);
        } catch {
          await fetchProfile(data.session);
        }
        return { sessionEstablished: true, emailConfirmationRequired: false };
      }
      return { sessionEstablished: false, emailConfirmationRequired: true };
    } catch (err: any) {
      const msg = formatAuthError(err, 'Failed to register account.');
      setError(msg);
      throw new Error(msg);
    } finally {
      setIsLoading(false);
    }
  };

  const signOut = async () => {
    setIsLoading(true);
    try {
      if (isSupabaseConfigured) {
        await supabase.auth.signOut({ scope: 'local' });
      } else {
        await clearDevSession();
      }
    } catch (err: any) {
      console.error('[AuthProvider] Sign out error:', err.message);
    } finally {
      setSession(null);
      setAuthUser(null);
      setUser(null);
      setIsLoading(false);
    }
  };

  const refreshProfile = async () => {
    await fetchProfile(session);
  };

  const completeProfile = async (
    firstName: string,
    lastName: string,
    department?: string,
    extra?: Partial<UserOnboardingRequest>
  ) => {
    setIsLoading(true);
    try {
      const updated = await api.completeOnboarding({
        first_name: firstName,
        last_name: lastName,
        department,
        requested_role: user?.requested_role || 'student',
        ...extra,
      });
      setUser(updated);
    } catch (err: any) {
      setError(err.message || 'Failed to complete profile onboarding.');
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const roles = useMemo(
    () => (user?.roles ?? []).filter((r): r is UserRole => r === 'student' || r === 'alumni' || r === 'admin'),
    [user]
  );
  const primaryRole: UserRole | 'guest' = useMemo(() => {
    if (!session || !user) return 'guest';
    if (roles.includes('admin')) return 'admin';
    if (roles.includes('alumni')) return 'alumni';
    return 'student';
  }, [session, user, roles]);

  const activeRole: UserRole | 'guest' = useMemo(() => {
    if (!session || !user) return 'guest';
    if (selectedRole && roles.includes(selectedRole)) return selectedRole;
    return primaryRole;
  }, [session, user, selectedRole, roles, primaryRole]);

  const switchRole = useCallback(
    (role: UserRole) => {
      if (roles.includes(role)) {
        setSelectedRole(role);
      }
    },
    [roles]
  );

  const isAuthenticated = Boolean(session && session.user);
  const isProfileComplete = Boolean(user?.is_profile_complete);

  const value = {
    session,
    authUser,
    user,
    primaryRole,
    activeRole,
    roles,
    switchRole,
    isLoading,
    isAuthenticated,
    isProfileComplete,
    error,
    signIn,
    signInWithDemo,
    signUp,
    signOut,
    refreshProfile,
    completeProfile,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
