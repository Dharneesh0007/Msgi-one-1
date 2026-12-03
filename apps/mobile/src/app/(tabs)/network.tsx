/**
 * MSGI One — Alumni Network Directory Screen (People & Companies)
 * Connects to live backend APIs: GET /api/v1/alumni, GET /api/v1/alumni/companies
 */

import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  View,
  Text,
  TextInput,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  RefreshControl,
  Linking,
} from 'react-native';
import { useRouter } from 'expo-router';
import { api } from '../../lib/api';
import { useAuth } from '../../context/AuthContext';
import { AlumniDirectoryItem } from '../../types/business';
import { Colors, Typography, Spacing, BorderRadius, Layout } from '../../constants/theme';
import { ModulePageLayout } from '../../components/ui/ModulePageLayout';
import { MSGIGlassCard } from '../../components/ui/MSGIGlassCard';
import { GlassTabs } from '../../components/ui/GlassTabs';
import { StatusBadge, EmptyState } from '../../components/ui/DesignSystem';

type DirectoryTab = 'people' | 'companies' | 'students' | 'verification';
type FilterMode = 'AND' | 'OR';
type SortMode = 'relevance' | 'name_asc' | 'year_desc' | 'year_asc' | 'company_asc';

export default function NetworkScreen() {
  const router = useRouter();
  const { activeRole } = useAuth();
  const isAlumniViewer = activeRole === 'alumni';
  const isAdminViewer = activeRole === 'admin';
  const canDiscoverStudents = isAlumniViewer || isAdminViewer;

  const [directoryTab, setDirectoryTab] = useState<DirectoryTab>(isAlumniViewer ? 'students' : 'people');
  useEffect(() => {
    setDirectoryTab((prev) => {
      if (!canDiscoverStudents && prev === 'students') return 'people';
      if (!isAdminViewer && prev === 'verification') return 'people';
      if (isAlumniViewer) return 'students';
      return prev;
    });
  }, [canDiscoverStudents, isAdminViewer, isAlumniViewer]);
  const [peopleQuery, setPeopleQuery] = useState('');
  const [companyQuery, setCompanyQuery] = useState('');

  // SOP Parameter 1 & 2: Comprehensive Multi-Filter, AND/OR & Sorting state
  const [showFilters, setShowFilters] = useState<boolean>(true);
  const [filterMode, setFilterMode] = useState<FilterMode>('AND');
  const [sortMode, setSortMode] = useState<SortMode>('relevance');
  const [filterYear, setFilterYear] = useState<number | null>(null);
  const [filterDept, setFilterDept] = useState<string>('');
  const [filterIndustry, setFilterIndustry] = useState<string>('');
  const [filterCompany, setFilterCompany] = useState<string>('');
  const [filterDesignation, setFilterDesignation] = useState<string>('');
  const [filterLocation, setFilterLocation] = useState<string>('');
  const [filterSkill, setFilterSkill] = useState<string>('');
  const [onlyHigherStudies, setOnlyHigherStudies] = useState<boolean>(false);
  const [onlyEntrepreneurs, setOnlyEntrepreneurs] = useState<boolean>(false);
  const [onlyMentors, setOnlyMentors] = useState<boolean>(false);
  const [studentYearOfStudy, setStudentYearOfStudy] = useState<string>('');
  const [studentGoal, setStudentGoal] = useState<string>('');
  const [page, setPage] = useState<number>(1);
  const [totalPages, setTotalPages] = useState<number>(1);
  const [serverFacets, setServerFacets] = useState<{
    years: number[];
    departments: string[];
    industries: string[];
    years_of_study?: string[];
  }>({ years: [], departments: [], industries: [], years_of_study: ['1st Year', '2nd Year', '3rd Year', '4th Year'] });
  const [queryMs, setQueryMs] = useState<number>(0);

  const [alumniList, setAlumniList] = useState<AlumniDirectoryItem[]>([]);
  const [studentList, setStudentList] = useState<any[]>([]);
  const [companiesList, setCompaniesList] = useState<any[]>([]);
  const [verificationsList, setVerificationsList] = useState<any[]>([]);
  const [totalAlumni, setTotalAlumni] = useState<number>(0);
  const [totalStudents, setTotalStudents] = useState<number>(0);
  const [totalPeople, setTotalPeople] = useState<number>(0);
  const [isLoadingPeople, setIsLoadingPeople] = useState<boolean>(true);
  const [isLoadingCompanies, setIsLoadingCompanies] = useState<boolean>(false);
  const [isLoadingVerifications, setIsLoadingVerifications] = useState<boolean>(false);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [selectedStudent, setSelectedStudent] = useState<any | null>(null);

  const fetchVerifications = useCallback(async () => {
    if (!isAdminViewer) return;
    try {
      setIsLoadingVerifications(true);
      const res = await api.getPendingVerifications();
      setVerificationsList(Array.isArray(res) ? res : []);
    } catch {
      setVerificationsList([]);
    } finally {
      setIsLoadingVerifications(false);
    }
  }, [isAdminViewer]);

  useEffect(() => {
    if (isAdminViewer && directoryTab === 'verification') {
      fetchVerifications();
    }
  }, [isAdminViewer, directoryTab, fetchVerifications]);

  const fetchPeople = useCallback(async () => {
    const t0 = typeof performance !== 'undefined' ? performance.now() : Date.now();
    try {
      setIsLoadingPeople(true);
      const params: Record<string, any> = {
        limit: 25,
        page,
        logic: filterMode,
        sort: sortMode,
      };
      if (peopleQuery.trim()) params.query = peopleQuery.trim();
      if (filterDept) params.department = filterDept;
      if (filterSkill.trim()) params.skill = filterSkill.trim();

      if (directoryTab === 'students' && canDiscoverStudents) {
        if (studentYearOfStudy) params.year_of_study = studentYearOfStudy;
        if (studentGoal.trim()) params.career_goal = studentGoal.trim();
        const stuRes = await api.listMsecStudents(params);
        const nextItems = stuRes?.items || [];
        setStudentList(nextItems);
        setTotalStudents(stuRes?.total ?? nextItems.length);
        setTotalPeople(stuRes?.total ?? nextItems.length);
        setTotalPages(stuRes?.total_pages ?? 1);
        if (stuRes?.facets) {
          setServerFacets((prev) => ({
            ...prev,
            departments: stuRes.facets.departments || prev.departments,
            years_of_study: stuRes.facets.years_of_study || prev.years_of_study,
          }));
        }
        if (typeof stuRes?.elapsed_ms === 'number') setQueryMs(Math.max(1, Math.round(stuRes.elapsed_ms)));
      } else {
        params.verified_only = false;
        if (filterYear) params.graduation_year = filterYear;
        if (filterIndustry) params.industry = filterIndustry;
        if (filterCompany.trim()) params.company = filterCompany.trim();
        if (filterDesignation.trim()) params.designation = filterDesignation.trim();
        if (filterLocation.trim()) params.location = filterLocation.trim();
        if (onlyHigherStudies) params.higher_studies = true;
        if (onlyEntrepreneurs) params.entrepreneur = true;
        if (onlyMentors) params.mentor_opt_in = true;

        const res = await api.searchAlumni(params);
        const nextItems = res?.items || [];
        const seen = new Set<string>();
        const deduped = nextItems.filter((item: any) => {
          const key = String(item.id || item.full_name || '').toLowerCase();
          if (!key || seen.has(key)) return false;
          seen.add(key);
          return true;
        });
        setTotalAlumni(res?.total ?? deduped.length);
        setTotalPeople(res?.total ?? deduped.length);
        setTotalPages(res?.total_pages ?? 1);
        if (res?.facets) {
          setServerFacets((prev) => ({
            ...prev,
            years: res.facets.years || prev.years,
            departments: res.facets.departments || prev.departments,
            industries: res.facets.industries || prev.industries,
          }));
        }
        if (typeof res?.elapsed_ms === 'number') setQueryMs(Math.max(1, Math.round(res.elapsed_ms)));
        setAlumniList(deduped);
      }
    } catch (err: any) {
      console.warn('[Network] Failed to fetch people:', err.message);
    } finally {
      const t1 = typeof performance !== 'undefined' ? performance.now() : Date.now();
      setQueryMs((prev) => prev || Math.max(1, Math.round(t1 - t0)));
      setIsLoadingPeople(false);
      setRefreshing(false);
    }
  }, [
    directoryTab,
    canDiscoverStudents,
    peopleQuery,
    page,
    filterMode,
    sortMode,
    filterDept,
    filterSkill,
    studentYearOfStudy,
    studentGoal,
    filterYear,
    filterIndustry,
    filterCompany,
    filterDesignation,
    filterLocation,
    onlyHigherStudies,
    onlyEntrepreneurs,
    onlyMentors,
  ]);

  const fetchCompanies = useCallback(async () => {
    try {
      setIsLoadingCompanies(true);
      const res = await api.listAlumniCompanies(companyQuery.trim() || undefined);
      setCompaniesList(Array.isArray(res) ? res : []);
    } catch (err: any) {
      console.warn('[Network] Failed to fetch companies:', err.message);
      setCompaniesList([]);
    } finally {
      setIsLoadingCompanies(false);
      setRefreshing(false);
    }
  }, [companyQuery]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchPeople();
    }, 220);
    return () => clearTimeout(timer);
  }, [fetchPeople]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchCompanies();
    }, 220);
    return () => clearTimeout(timer);
  }, [fetchCompanies]);

  useEffect(() => {
    setPage(1);
  }, [
    peopleQuery,
    filterMode,
    sortMode,
    filterDept,
    filterSkill,
    studentYearOfStudy,
    studentGoal,
    filterYear,
    filterIndustry,
    filterCompany,
    filterDesignation,
    filterLocation,
    onlyHigherStudies,
    onlyEntrepreneurs,
    onlyMentors,
  ]);

  const filterOptions = useMemo(() => {
    if (serverFacets.years.length > 0 || serverFacets.departments.length > 0) {
      return {
        years: serverFacets.years,
        depts: serverFacets.departments,
        departments: serverFacets.departments,
        industries: serverFacets.industries,
        years_of_study: serverFacets.years_of_study || ['1st Year', '2nd Year', '3rd Year', '4th Year'],
      };
    }
    const years = new Set<number>();
    const depts = new Set<string>();
    const industries = new Set<string>();
    for (const a of alumniList) {
      if (a.graduation_year) years.add(a.graduation_year);
      if (a.major) depts.add(a.major);
      if (a.industry) industries.add(a.industry);
    }
    return {
      years: Array.from(years).sort((a, b) => b - a),
      depts: Array.from(depts).sort(),
      departments: Array.from(depts).sort(),
      industries: Array.from(industries).sort(),
      years_of_study: ['1st Year', '2nd Year', '3rd Year', '4th Year'],
    };
  }, [alumniList, serverFacets]);

  const activeFilterCount = useMemo(() => {
    let c = 0;
    if (filterYear) c++;
    if (filterDept) c++;
    if (filterIndustry) c++;
    if (filterCompany.trim()) c++;
    if (filterDesignation.trim()) c++;
    if (filterLocation.trim()) c++;
    if (filterSkill.trim()) c++;
    if (onlyHigherStudies) c++;
    if (onlyEntrepreneurs) c++;
    if (onlyMentors) c++;
    if (studentYearOfStudy) c++;
    if (studentGoal.trim()) c++;
    return c;
  }, [
    filterYear,
    filterDept,
    filterIndustry,
    filterCompany,
    filterDesignation,
    filterLocation,
    filterSkill,
    onlyHigherStudies,
    onlyEntrepreneurs,
    onlyMentors,
    studentYearOfStudy,
    studentGoal,
  ]);

  const resetAllFilters = () => {
    setPeopleQuery('');
    setFilterYear(null);
    setFilterDept('');
    setFilterIndustry('');
    setFilterCompany('');
    setFilterDesignation('');
    setFilterLocation('');
    setFilterSkill('');
    setOnlyHigherStudies(false);
    setOnlyEntrepreneurs(false);
    setOnlyMentors(false);
    setStudentYearOfStudy('');
    setStudentGoal('');
    setSortMode('relevance');
    setPage(1);
  };

  const filteredAndSortedAlumni = useMemo(() => {
    const compQ = filterCompany.trim().toLowerCase();
    const desigQ = filterDesignation.trim().toLowerCase();
    const locQ = filterLocation.trim().toLowerCase();
    const skillQ = filterSkill.trim().toLowerCase();

    const filtered = alumniList.filter((a: any) => {
      const checks: boolean[] = [];
      if (filterYear) checks.push(a.graduation_year === filterYear);
      if (filterDept) checks.push((a.major || '').toLowerCase() === filterDept.toLowerCase());
      if (filterIndustry) checks.push((a.industry || '').toLowerCase() === filterIndustry.toLowerCase());
      if (compQ) checks.push((a.current_company || '').toLowerCase().includes(compQ));
      if (desigQ) checks.push(`${a.current_title || ''} ${a.headline || ''}`.toLowerCase().includes(desigQ));
      if (locQ) checks.push(`${a.city || ''} ${a.country || ''}`.toLowerCase().includes(locQ));
      if (skillQ) {
        const skillsArr: string[] = Array.isArray(a.skills) ? a.skills : [];
        checks.push(skillsArr.some((s) => s.toLowerCase().includes(skillQ)));
      }
      if (onlyHigherStudies) {
        const txt = `${a.degree || ''} ${a.headline || ''} ${a.bio || ''} ${(a.advisory_topics || []).join(' ')}`.toLowerCase();
        checks.push(/ms|m\.s|m\.tech|phd|mba|graduate studies|master/.test(txt));
      }
      if (onlyEntrepreneurs) {
        const txt = `${a.current_title || ''} ${a.headline || ''} ${a.current_company || ''} ${a.bio || ''}`.toLowerCase();
        checks.push(/founder|co-founder|founding|ceo|startup|entrepreneur/.test(txt));
      }
      if (onlyMentors) {
        checks.push(Boolean(a.mentor_opt_in));
      }

      if (checks.length === 0) return true;
      return filterMode === 'AND' ? checks.every(Boolean) : checks.some(Boolean);
    });

    const sorted = [...filtered];
    if (sortMode === 'name_asc') {
      sorted.sort((a, b) => (a.full_name || '').localeCompare(b.full_name || ''));
    } else if (sortMode === 'year_desc') {
      sorted.sort((a, b) => (b.graduation_year || 0) - (a.graduation_year || 0));
    } else if (sortMode === 'year_asc') {
      sorted.sort((a, b) => (a.graduation_year || 9999) - (b.graduation_year || 9999));
    } else if (sortMode === 'company_asc') {
      sorted.sort((a, b) => (a.current_company || 'zzz').localeCompare(b.current_company || 'zzz'));
    }
    return sorted;
  }, [
    alumniList,
    filterMode,
    sortMode,
    filterYear,
    filterDept,
    filterIndustry,
    filterCompany,
    filterDesignation,
    filterLocation,
    filterSkill,
    onlyHigherStudies,
    onlyEntrepreneurs,
    onlyMentors,
  ]);

  const onRefresh = () => {
    setRefreshing(true);
    if (directoryTab === 'verification' && isAdminViewer) {
      fetchVerifications();
    } else if (directoryTab === 'companies') {
      fetchCompanies();
    } else {
      fetchPeople();
    }
  };

  return (
    <ModulePageLayout
      activeNavId="network"
      title="Network"
      subtitle={
        isAdminViewer
          ? 'Manage students, alumni, partner companies & verification queues'
          : isAlumniViewer
            ? 'Discover MSEC students, connect with fellow alumni & partner companies'
            : 'Discover verified alumni & partner companies'
      }
      icon="👥"
      scrollable={false}
    >
      <View style={styles.container}>
        {/* Top Glass Tabs + Tab-Specific Search */}
        <View style={styles.searchContainer}>
          <View style={styles.tabsRow}>
            <GlassTabs
              options={
                isAdminViewer
                  ? [
                      { id: 'students', label: 'Students', badge: totalStudents || studentList.length },
                      { id: 'people', label: 'Alumni', badge: totalAlumni || filteredAndSortedAlumni.length },
                      { id: 'companies', label: 'Companies', badge: companiesList.length },
                      { id: 'verification', label: 'Verification', badge: verificationsList.length },
                    ]
                  : isAlumniViewer
                    ? [
                        { id: 'students', label: 'Discover Students', badge: totalStudents || studentList.length },
                        { id: 'people', label: 'Discover Alumni', badge: totalAlumni || filteredAndSortedAlumni.length },
                        { id: 'companies', label: 'Companies', badge: companiesList.length },
                      ]
                    : [
                        { id: 'people', label: 'Discover Alumni', badge: totalAlumni || filteredAndSortedAlumni.length },
                        { id: 'companies', label: 'Companies', badge: companiesList.length },
                      ]
              }
              selected={directoryTab}
              onSelect={(id) => {
                setPage(1);
                setDirectoryTab(id as DirectoryTab);
              }}
            />
          </View>

          <View style={{ flexDirection: 'row', gap: 8, alignItems: 'center' }}>
            <TextInput
              style={[styles.searchInput, { flex: 1 }]}
              placeholder={
                directoryTab === 'companies'
                  ? 'Search companies by name or industry...'
                  : directoryTab === 'students'
                    ? 'Search MSEC students by name, department or roll no...'
                    : 'Keyword search: name, company, skill, major, location...'
              }
              placeholderTextColor={Colors.textMuted}
              value={directoryTab === 'companies' ? companyQuery : peopleQuery}
              onChangeText={directoryTab === 'companies' ? setCompanyQuery : setPeopleQuery}
            />
            {(directoryTab === 'people' || directoryTab === 'students') && (
              <TouchableOpacity
                style={[styles.filterToggleBtn, showFilters && styles.filterToggleBtnActive]}
                onPress={() => setShowFilters((s) => !s)}
              >
                <Text style={[styles.filterToggleText, showFilters && { color: '#FFFFFF' }]}>
                  🎛️ Filters{activeFilterCount > 0 ? ` (${activeFilterCount})` : ''}
                </Text>
              </TouchableOpacity>
            )}
          </View>
        </View>

        <ScrollView
          contentContainerStyle={styles.listContent}
          refreshControl={
            <RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={[Colors.primary]} />
          }
        >
          {directoryTab === 'people' ? (
            <>
              {/* SOP Parameter 1 & 2: Multi-Filter, AND/OR Condition, Sort & Reset Panel */}
              {showFilters && (
                <MSGIGlassCard variant="strong" style={styles.sopFilterCard}>
                  <View style={styles.sopTopBar}>
                    <Text style={styles.sopTitle}>
                      Alumni Directory Filters ({filteredAndSortedAlumni.length} of {totalPeople} • {queryMs}ms)
                    </Text>
                    <View style={{ flexDirection: 'row', gap: 6, alignItems: 'center' }}>
                      <TouchableOpacity
                        style={styles.modePill}
                        onPress={() => setFilterMode((m) => (m === 'AND' ? 'OR' : 'AND'))}
                      >
                        <Text style={styles.modePillText}>Logic: {filterMode}</Text>
                      </TouchableOpacity>
                      {(activeFilterCount > 0 || peopleQuery.trim() || sortMode !== 'relevance') && (
                        <TouchableOpacity style={styles.resetPill} onPress={resetAllFilters}>
                          <Text style={styles.resetPillText}>Reset Filters</Text>
                        </TouchableOpacity>
                      )}
                    </View>
                  </View>

                  {/* Text attribute filters: Company, Designation, Location, Skill */}
                  <View style={styles.filterInputsGrid}>
                    <TextInput
                      style={styles.miniInput}
                      placeholder="Company (e.g. Microsoft)"
                      placeholderTextColor={Colors.textMuted}
                      value={filterCompany}
                      onChangeText={setFilterCompany}
                    />
                    <TextInput
                      style={styles.miniInput}
                      placeholder="Designation (e.g. Engineer)"
                      placeholderTextColor={Colors.textMuted}
                      value={filterDesignation}
                      onChangeText={setFilterDesignation}
                    />
                    <TextInput
                      style={styles.miniInput}
                      placeholder="Location (e.g. Japan, India)"
                      placeholderTextColor={Colors.textMuted}
                      value={filterLocation}
                      onChangeText={setFilterLocation}
                    />
                    <TextInput
                      style={styles.miniInput}
                      placeholder="Skill (e.g. Python, Azure)"
                      placeholderTextColor={Colors.textMuted}
                      value={filterSkill}
                      onChangeText={setFilterSkill}
                    />
                  </View>

                  {/* Batch / Year chips */}
                  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipsScroll}>
                    <Text style={styles.chipGroupLabel}>Batch:</Text>
                    <TouchableOpacity
                      style={[styles.sopChip, !filterYear && styles.sopChipActive]}
                      onPress={() => setFilterYear(null)}
                    >
                      <Text style={[styles.sopChipText, !filterYear && { color: '#FFFFFF' }]}>All</Text>
                    </TouchableOpacity>
                    {filterOptions.years.map((yr) => (
                      <TouchableOpacity
                        key={yr}
                        style={[styles.sopChip, filterYear === yr && styles.sopChipActive]}
                        onPress={() => setFilterYear(filterYear === yr ? null : yr)}
                      >
                        <Text style={[styles.sopChipText, filterYear === yr && { color: '#FFFFFF' }]}>{yr}</Text>
                      </TouchableOpacity>
                    ))}
                  </ScrollView>

                  {/* Department & Industry chips */}
                  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipsScroll}>
                    <Text style={styles.chipGroupLabel}>Dept:</Text>
                    {filterOptions.depts.map((d) => (
                      <TouchableOpacity
                        key={d}
                        style={[styles.sopChip, filterDept === d && styles.sopChipActive]}
                        onPress={() => setFilterDept(filterDept === d ? '' : d)}
                      >
                        <Text style={[styles.sopChipText, filterDept === d && { color: '#FFFFFF' }]}>{d}</Text>
                      </TouchableOpacity>
                    ))}
                    <Text style={[styles.chipGroupLabel, { marginLeft: 6 }]}>Industry:</Text>
                    {filterOptions.industries.map((ind) => (
                      <TouchableOpacity
                        key={ind}
                        style={[styles.sopChip, filterIndustry === ind && styles.sopChipActive]}
                        onPress={() => setFilterIndustry(filterIndustry === ind ? '' : ind)}
                      >
                        <Text style={[styles.sopChipText, filterIndustry === ind && { color: '#FFFFFF' }]}>{ind}</Text>
                      </TouchableOpacity>
                    ))}
                  </ScrollView>

                  {/* Higher Studies, Entrepreneurs, Mentorship + Sort */}
                  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipsScroll}>
                    <TouchableOpacity
                      style={[styles.sopChip, onlyHigherStudies && styles.sopChipGold]}
                      onPress={() => setOnlyHigherStudies((v) => !v)}
                    >
                      <Text style={styles.sopChipText}>🎓 Higher Studies</Text>
                    </TouchableOpacity>
                    <TouchableOpacity
                      style={[styles.sopChip, onlyEntrepreneurs && styles.sopChipGold]}
                      onPress={() => setOnlyEntrepreneurs((v) => !v)}
                    >
                      <Text style={styles.sopChipText}>🚀 Entrepreneurs</Text>
                    </TouchableOpacity>
                    <TouchableOpacity
                      style={[styles.sopChip, onlyMentors && styles.sopChipGold]}
                      onPress={() => setOnlyMentors((v) => !v)}
                    >
                      <Text style={styles.sopChipText}>🤝 Mentorship Available</Text>
                    </TouchableOpacity>
                    <Text style={[styles.chipGroupLabel, { marginLeft: 6 }]}>Sort:</Text>
                    {(
                      [
                        ['relevance', 'Relevance'],
                        ['name_asc', 'Name A–Z'],
                        ['year_desc', 'Batch Newest'],
                        ['year_asc', 'Batch Oldest'],
                        ['company_asc', 'Company A–Z'],
                      ] as [SortMode, string][]
                    ).map(([id, label]) => (
                      <TouchableOpacity
                        key={id}
                        style={[styles.sopChip, sortMode === id && styles.sopChipActive]}
                        onPress={() => setSortMode(id)}
                      >
                        <Text style={[styles.sopChipText, sortMode === id && { color: '#FFFFFF' }]}>{label}</Text>
                      </TouchableOpacity>
                    ))}
                  </ScrollView>
                </MSGIGlassCard>
              )}

              <View style={styles.privacyBanner}>
                <Text style={styles.privacyBannerText}>
                  🔒 Institutional Directory: Direct emails and phone numbers are protected under FERPA/GDPR compliance.
                </Text>
              </View>

              {isLoadingPeople && !refreshing ? (
                <View style={styles.loadingBox}>
                  <ActivityIndicator size="large" color={Colors.primary} />
                  <Text style={styles.loadingText}>Loading verified directory...</Text>
                </View>
              ) : filteredAndSortedAlumni.length === 0 ? (
                <EmptyState
                  title="No matching alumni"
                  description="Try switching filter logic (AND/OR) or resetting active filters."
                />
              ) : (
                filteredAndSortedAlumni.map((alumnus) => {
                  const hasLoc = Boolean(alumnus.city || alumnus.country);
                  const locString = alumnus.city && alumnus.country
                    ? `${alumnus.city}, ${alumnus.country}`
                    : alumnus.country || alumnus.city || '';
                  return (
                    <MSGIGlassCard
                      key={alumnus.id}
                      onPress={() => router.push(`/(tabs)/alumni-detail?id=${alumnus.id}` as any)}
                    >
                      <View style={styles.cardHeader}>
                        <View style={styles.avatar}>
                          <Text style={styles.avatarText}>{alumnus.full_name?.[0] || 'A'}</Text>
                        </View>
                        <View style={styles.cardInfo}>
                          <View style={styles.nameRow}>
                            <Text style={styles.nameText}>{alumnus.full_name}</Text>
                            {(alumnus as any).provenance === 'synthetic_demo' ? (
                              <StatusBadge label="Synthetic Demo" tone="gold" />
                            ) : alumnus.is_verified ? (
                              <StatusBadge label="✓ Verified" tone="success" />
                            ) : (
                              <StatusBadge label="Pending Verification" tone="muted" />
                            )}
                            {alumnus.mentor_opt_in ? (
                              <StatusBadge label="Mentor" tone="navy" />
                            ) : null}
                          </View>
                          <Text style={styles.headlineText}>
                            {alumnus.current_title || 'Alumni'}
                            {alumnus.current_company ? ` at ${alumnus.current_company}` : ''}
                          </Text>
                          <Text style={styles.locationText}>
                            {hasLoc ? `📍 ${locString} • ` : ''}
                            Class of {alumnus.graduation_year} ({alumnus.major})
                          </Text>
                        </View>
                      </View>

                      <View style={styles.cardFooter}>
                        <TouchableOpacity
                          style={styles.viewBtn}
                          onPress={() => router.push(`/(tabs)/alumni-detail?id=${alumnus.id}` as any)}
                        >
                          <Text style={styles.viewBtnText}>View Full Profile →</Text>
                        </TouchableOpacity>
                      </View>
                    </MSGIGlassCard>
                  );
                })
              )}
              {totalPages > 1 && (
                <View style={styles.paginationRow}>
                  <TouchableOpacity
                    style={[styles.pageBtn, page <= 1 && styles.pageBtnDisabled]}
                    disabled={page <= 1}
                    onPress={() => setPage((p) => Math.max(1, p - 1))}
                  >
                    <Text style={styles.pageBtnText}>← Prev</Text>
                  </TouchableOpacity>
                  <Text style={styles.pageInfoText}>
                    Page {page} of {totalPages} • {totalPeople} records ({queryMs}ms)
                  </Text>
                  <TouchableOpacity
                    style={[styles.pageBtn, page >= totalPages && styles.pageBtnDisabled]}
                    disabled={page >= totalPages}
                    onPress={() => setPage((p) => Math.min(totalPages, p + 1))}
                  >
                    <Text style={styles.pageBtnText}>Next →</Text>
                  </TouchableOpacity>
                </View>
              )}
            </>
          ) : directoryTab === 'students' ? (
            <>
              {showFilters && (
                <MSGIGlassCard variant="strong" style={styles.sopFilterCard}>
                  <View style={styles.sopTopBar}>
                    <Text style={styles.sopTitle}>
                      Student Directory Filters ({studentList.length} of {totalPeople} • {queryMs}ms)
                    </Text>
                    <View style={{ flexDirection: 'row', gap: 6, alignItems: 'center' }}>
                      <TouchableOpacity
                        style={styles.modePill}
                        onPress={() => setFilterMode((m) => (m === 'AND' ? 'OR' : 'AND'))}
                      >
                        <Text style={styles.modePillText}>Logic: {filterMode}</Text>
                      </TouchableOpacity>
                      {(activeFilterCount > 0 || peopleQuery.trim() || sortMode !== 'relevance') && (
                        <TouchableOpacity style={styles.resetPill} onPress={resetAllFilters}>
                          <Text style={styles.resetPillText}>Reset Filters</Text>
                        </TouchableOpacity>
                      )}
                    </View>
                  </View>

                  <View style={styles.filterInputsGrid}>
                    <TextInput
                      style={styles.miniInput}
                      placeholder="Skill (e.g. Python, PyTorch)"
                      placeholderTextColor={Colors.textMuted}
                      value={filterSkill}
                      onChangeText={setFilterSkill}
                    />
                    <TextInput
                      style={styles.miniInput}
                      placeholder="Career Goal (e.g. AI, Cloud)"
                      placeholderTextColor={Colors.textMuted}
                      value={studentGoal}
                      onChangeText={setStudentGoal}
                    />
                  </View>

                  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipsScroll}>
                    <Text style={styles.chipGroupLabel}>Year:</Text>
                    {['1st Year', '2nd Year', '3rd Year', '4th Year'].map((yr) => (
                      <TouchableOpacity
                        key={yr}
                        style={[styles.sopChip, studentYearOfStudy === yr && styles.sopChipActive]}
                        onPress={() => setStudentYearOfStudy(studentYearOfStudy === yr ? '' : yr)}
                      >
                        <Text style={[styles.sopChipText, studentYearOfStudy === yr && { color: '#FFFFFF' }]}>
                          {yr}
                        </Text>
                      </TouchableOpacity>
                    ))}
                    <Text style={[styles.chipGroupLabel, { marginLeft: 8 }]}>Dept:</Text>
                    {(filterOptions.depts || []).map((dept) => (
                      <TouchableOpacity
                        key={dept}
                        style={[styles.sopChip, filterDept === dept && styles.sopChipActive]}
                        onPress={() => setFilterDept(filterDept === dept ? '' : dept)}
                      >
                        <Text style={[styles.sopChipText, filterDept === dept && { color: '#FFFFFF' }]}>
                          {dept}
                        </Text>
                      </TouchableOpacity>
                    ))}
                  </ScrollView>
                </MSGIGlassCard>
              )}

              {isLoadingPeople && !refreshing ? (
                <View style={styles.loadingBox}>
                  <ActivityIndicator size="large" color={Colors.primary} />
                  <Text style={styles.loadingText}>Loading MSEC students...</Text>
                </View>
              ) : studentList.length === 0 ? (
                <EmptyState
                  title="No MSEC Students Found"
                  description="Try searching by name, CSE, AI & DS, IT, ECE, or roll number."
                />
              ) : (
                studentList.map((student) => (
                  <MSGIGlassCard key={student.id}>
                    <View style={styles.cardHeader}>
                      <View style={[styles.avatar, { backgroundColor: '#0F766E' }]}>
                        <Text style={styles.avatarText}>{student.full_name?.[0] || 'S'}</Text>
                      </View>
                      <View style={styles.cardInfo}>
                        <View style={styles.nameRow}>
                          <Text style={styles.nameText}>{student.full_name}</Text>
                          <StatusBadge label={student.year_of_study} tone="success" />
                          <StatusBadge label={student.department} tone="navy" />
                          {student.provenance === 'synthetic_demo' ? (
                            <StatusBadge label="Demo" tone="gold" />
                          ) : null}
                        </View>
                        <Text style={styles.headlineText}>
                          MSEC • {student.degree_program} ({student.department})
                          {student.career_goal ? ` • Goal: ${student.career_goal}` : ''}
                        </Text>
                        <Text style={styles.locationText}>
                          🆔 Roll No: {student.roll_number} • Batch {student.enrollment_year}–{student.expected_graduation_year}
                        </Text>
                        {Array.isArray(student.skills) && student.skills.length > 0 ? (
                          <Text style={[styles.headlineText, { marginTop: 3 }]}>
                            Skills: {student.skills.join(', ')}
                          </Text>
                        ) : null}
                      </View>
                    </View>
                    <View style={styles.cardFooter}>
                      <TouchableOpacity
                        style={styles.viewBtn}
                        onPress={() => setSelectedStudent(student)}
                      >
                        <Text style={styles.viewBtnText}>View Student Profile</Text>
                      </TouchableOpacity>
                    </View>
                  </MSGIGlassCard>
                ))
              )}
              {totalPages > 1 && (
                <View style={styles.paginationRow}>
                  <TouchableOpacity
                    style={[styles.pageBtn, page <= 1 && styles.pageBtnDisabled]}
                    disabled={page <= 1}
                    onPress={() => setPage((p) => Math.max(1, p - 1))}
                  >
                    <Text style={styles.pageBtnText}>← Prev</Text>
                  </TouchableOpacity>
                  <Text style={styles.pageInfoText}>
                    Page {page} of {totalPages} • {totalPeople} students ({queryMs}ms)
                  </Text>
                  <TouchableOpacity
                    style={[styles.pageBtn, page >= totalPages && styles.pageBtnDisabled]}
                    disabled={page >= totalPages}
                    onPress={() => setPage((p) => Math.min(totalPages, p + 1))}
                  >
                    <Text style={styles.pageBtnText}>Next →</Text>
                  </TouchableOpacity>
                </View>
              )}
            </>
          ) : directoryTab === 'verification' && isAdminViewer ? (
            <>
              {isLoadingVerifications ? (
                <View style={styles.loadingBox}>
                  <ActivityIndicator size="large" color={Colors.primary} />
                  <Text style={styles.loadingText}>Loading verification queue...</Text>
                </View>
              ) : verificationsList.length === 0 ? (
                <EmptyState
                  title="No Pending Verifications"
                  description="All institutional verification requests have been reviewed."
                />
              ) : (
                verificationsList.map((req) => (
                  <MSGIGlassCard key={req.id}>
                    <View style={styles.cardHeader}>
                      <View style={[styles.avatar, { backgroundColor: '#1E3A8A' }]}>
                        <Text style={styles.avatarText}>{req.user_name?.[0] || 'V'}</Text>
                      </View>
                      <View style={styles.cardInfo}>
                        <View style={styles.nameRow}>
                          <Text style={styles.nameText}>{req.user_name || req.user_email}</Text>
                          <StatusBadge label={`Role: ${req.requested_role}`} tone="navy" />
                          <StatusBadge label={req.status} tone={req.status === 'approved' ? 'success' : req.status === 'rejected' ? 'muted' : 'gold'} />
                        </View>
                        <Text style={styles.headlineText}>{req.user_email}</Text>
                      </View>
                    </View>
                    {req.status === 'pending' && (
                      <View style={[styles.cardFooter, { gap: 8 }]}>
                        <TouchableOpacity
                          style={[styles.viewBtn, { backgroundColor: '#15803D' }]}
                          onPress={async () => {
                            await api.decideVerification(req.id, 'approved', 'Approved via Admin Network Verification');
                            fetchVerifications();
                          }}
                        >
                          <Text style={styles.viewBtnText}>Approve</Text>
                        </TouchableOpacity>
                        <TouchableOpacity
                          style={[styles.viewBtn, { backgroundColor: '#B91C1C' }]}
                          onPress={async () => {
                            await api.decideVerification(req.id, 'rejected', 'Rejected via Admin Network Verification');
                            fetchVerifications();
                          }}
                        >
                          <Text style={styles.viewBtnText}>Reject</Text>
                        </TouchableOpacity>
                      </View>
                    )}
                  </MSGIGlassCard>
                ))
              )}
            </>
          ) : (
            /* Companies Tab */
            <>
              {isLoadingCompanies && !refreshing ? (
                <View style={styles.loadingBox}>
                  <ActivityIndicator size="large" color={Colors.primary} />
                  <Text style={styles.loadingText}>Aggregating verified alumni companies...</Text>
                </View>
              ) : companiesList.length === 0 ? (
                <EmptyState
                  title="No companies matched"
                  description="No verified alumni employers or active CareerBridge companies matched your search."
                />
              ) : (
                companiesList.map((company) => (
                  <MSGIGlassCard
                    key={company.key}
                    onPress={() =>
                      router.push(`/(tabs)/company-detail?name=${encodeURIComponent(company.name)}` as any)
                    }
                  >
                    <View style={styles.cardHeader}>
                      <View style={styles.companyLogo}>
                        <Text style={styles.companyLogoText}>
                          {company.name?.[0]?.toUpperCase() || 'C'}
                        </Text>
                      </View>
                      <View style={styles.cardInfo}>
                        <View style={styles.nameRow}>
                          <Text style={styles.nameText}>{company.name}</Text>
                          <StatusBadge label={`${company.alumni_count} Alumni`} tone="gold" />
                          {company.job_count > 0 && (
                            <StatusBadge label={`${company.job_count} Jobs`} tone="navy" />
                          )}
                        </View>
                        <Text style={styles.headlineText}>{company.industry}</Text>
                        {company.locations?.length > 0 ? (
                          <Text style={styles.locationText}>
                            📍 {company.locations.join(' • ')}
                          </Text>
                        ) : null}
                      </View>
                    </View>

                    <View style={styles.cardFooter}>
                      <TouchableOpacity
                        style={styles.viewBtn}
                        onPress={() =>
                          router.push(
                            `/(tabs)/company-detail?name=${encodeURIComponent(company.name)}` as any
                          )
                        }
                      >
                        <Text style={styles.viewBtnText}>View Company Details →</Text>
                      </TouchableOpacity>
                    </View>
                  </MSGIGlassCard>
                ))
              )}
            </>
          )}
        </ScrollView>

        {selectedStudent && (
          <View style={styles.modalBackdrop}>
            <View style={styles.modalCard}>
              <Text style={styles.modalTitle}>{selectedStudent.full_name}</Text>
              <Text style={styles.headlineText}>
                MSEC {selectedStudent.year_of_study} • {selectedStudent.department}
              </Text>
              <Text style={styles.locationText}>
                Roll No: {selectedStudent.roll_number} • Batch {selectedStudent.enrollment_year}–{selectedStudent.expected_graduation_year}
              </Text>
              {selectedStudent.career_interests?.length > 0 && (
                <Text style={styles.locationText}>
                  Interests: {selectedStudent.career_interests.join(', ')}
                </Text>
              )}
              <View style={{ flexDirection: 'row', gap: 10, marginTop: Spacing.md }}>
                {selectedStudent.email ? (
                  <TouchableOpacity
                    style={[styles.viewBtn, { flex: 1, alignItems: 'center' }]}
                    onPress={() => {
                      const mailto = `mailto:${selectedStudent.email}?subject=MSGI%20One%20Mentorship`;
                      Linking.openURL(mailto).catch(() => { });
                    }}
                  >
                    <Text style={styles.viewBtnText}>Email Student</Text>
                  </TouchableOpacity>
                ) : null}
                <TouchableOpacity
                  style={[styles.viewBtn, { flex: 1, alignItems: 'center', backgroundColor: Colors.textSecondary }]}
                  onPress={() => setSelectedStudent(null)}
                >
                  <Text style={styles.viewBtnText}>Close</Text>
                </TouchableOpacity>
              </View>
            </View>
          </View>
        )}
      </View>
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FB' },
  searchContainer: {
    backgroundColor: 'rgba(255, 255, 255, 0.85)',
    padding: Spacing.md,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
    gap: Spacing.sm,
  },
  tabsRow: {
    alignItems: 'center',
  },
  searchInput: {
    ...Typography.presets.body,
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.full,
    paddingHorizontal: Spacing.md,
    paddingVertical: 10,
    fontSize: Typography.fontSize.sm,
    color: Colors.text,
  },
  listContent: {
    padding: Spacing.md,
    paddingBottom: Spacing.xxl,
    width: '100%',
    maxWidth: Layout.maxContentWidth,
    alignSelf: 'center',
  },
  privacyBanner: {
    backgroundColor: 'rgba(240, 253, 244, 0.85)',
    borderWidth: 1,
    borderColor: '#BBF7D0',
    borderRadius: BorderRadius.md,
    padding: Spacing.sm,
    marginBottom: Spacing.md,
  },
  privacyBannerText: { fontSize: Typography.fontSize.xs, color: '#166534', lineHeight: 16 },
  loadingBox: { paddingVertical: Spacing.xl, alignItems: 'center' },
  loadingText: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary, marginTop: Spacing.sm },
  filterToggleBtn: {
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: BorderRadius.md,
    borderWidth: 1,
    borderColor: Colors.primary,
    backgroundColor: '#FFFFFF',
  },
  filterToggleBtnActive: {
    backgroundColor: Colors.primary,
  },
  filterToggleText: {
    fontSize: 12.5,
    fontWeight: '700',
    color: Colors.primary,
  },
  sopFilterCard: {
    padding: 12,
    gap: 8,
    marginBottom: Spacing.sm,
  },
  sopTopBar: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: 8,
  },
  sopTitle: {
    ...Typography.presets.label,
    fontSize: 13,
    color: Colors.primaryDark,
  },
  modePill: {
    backgroundColor: '#EFF6FF',
    borderWidth: 1,
    borderColor: Colors.primary,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  modePillText: {
    fontSize: 11.5,
    fontWeight: '700',
    color: Colors.primary,
  },
  resetPill: {
    backgroundColor: '#FEE2E2',
    borderRadius: BorderRadius.full,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  resetPillText: {
    fontSize: 11.5,
    fontWeight: '700',
    color: '#B91C1C',
  },
  filterInputsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  miniInput: {
    flex: 1,
    minWidth: 150,
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: 10,
    paddingVertical: 7,
    fontSize: 12.5,
    color: Colors.text,
  },
  chipsScroll: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingVertical: 2,
  },
  chipGroupLabel: {
    fontSize: 11.5,
    fontWeight: '700',
    color: Colors.textSecondary,
    marginRight: 2,
  },
  sopChip: {
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: BorderRadius.full,
    backgroundColor: '#F1F5F9',
    borderWidth: 1,
    borderColor: Colors.border,
  },
  sopChipActive: {
    backgroundColor: Colors.primary,
    borderColor: Colors.primary,
  },
  sopChipGold: {
    backgroundColor: '#FEF3C7',
    borderColor: Colors.accent,
  },
  sopChipText: {
    fontSize: 11.5,
    fontWeight: '600',
    color: Colors.primaryDark,
  },
  cardHeader: { flexDirection: 'row', alignItems: 'center', gap: Spacing.md },
  avatar: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: Colors.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  avatarText: { color: Colors.accentLight, fontSize: 18, fontWeight: '700' },
  companyLogo: {
    width: 48,
    height: 48,
    borderRadius: 14,
    backgroundColor: Colors.primaryDark,
    justifyContent: 'center',
    alignItems: 'center',
  },
  companyLogoText: { color: Colors.accentLight, fontSize: 18, fontWeight: '700' },
  cardInfo: { flex: 1 },
  nameRow: { flexDirection: 'row', alignItems: 'center', gap: 6, flexWrap: 'wrap' },
  nameText: { ...Typography.presets.label, fontSize: 15.5, color: Colors.primaryDark },
  headlineText: { ...Typography.presets.body, fontSize: 13, color: Colors.textSecondary, marginTop: 2 },
  locationText: { ...Typography.presets.body, fontSize: 12, color: Colors.primary, marginTop: 4 },
  cardFooter: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    marginTop: Spacing.sm,
    paddingTop: Spacing.xs,
    borderTopWidth: 1,
    borderTopColor: 'rgba(226, 232, 240, 0.6)',
  },
  viewBtn: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 14,
    paddingVertical: 8,
  },
  viewBtnText: { ...Typography.presets.button, color: '#FFFFFF', fontSize: 12 },
  modalBackdrop: {
    position: 'absolute',
    inset: 0 as any,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: Spacing.md,
  },
  modalCard: {
    width: '100%',
    maxWidth: 420,
    backgroundColor: '#FFFFFF',
    borderRadius: BorderRadius.lg,
    padding: Spacing.lg,
  },
  modalTitle: { ...Typography.presets.displayHeading, fontSize: 20, color: Colors.primaryDark },
  paginationRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: Spacing.md,
    gap: 10,
  },
  pageBtn: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 14,
    paddingVertical: 8,
  },
  pageBtnDisabled: {
    backgroundColor: '#CBD5E1',
  },
  pageBtnText: {
    color: '#FFFFFF',
    fontSize: 12.5,
    fontWeight: '700',
  },
  pageInfoText: {
    fontSize: 12.5,
    color: Colors.textSecondary,
    fontWeight: '600',
  },
});
