import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  View,
  Text,
  TextInput,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Modal,
  StyleSheet,
  useWindowDimensions,
} from 'react-native';
import { useRouter } from 'expo-router';
import { api } from '../../lib/api';
import { AlumniMap, MapAlumniPin, MapFocusTarget } from '../../components/map/AlumniMap';
import { GlobalAvatarAndPrivacyPanel } from '../../components/map/GlobalAvatarAndPrivacyPanel';
import { ModulePageLayout } from '../../components/ui/ModulePageLayout';
import { StatusBadge, EmptyState } from '../../components/ui/DesignSystem';
import { RegionalLocation } from '../../types/business';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';

export default function GlobalConnectScreen() {
  const router = useRouter();
  const { width, height: windowHeight } = useWindowDimensions();
  const isDesktop = width >= 960;
  const isWideDesktop = width >= 1180;

  const [pins, setPins] = useState<MapAlumniPin[]>([]);
  const [locations, setLocations] = useState<RegionalLocation[]>([]);
  const [chaptersCount, setChaptersCount] = useState<number>(0);
  const [totalEligibleAlumni, setTotalEligibleAlumni] = useState<number>(0);

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCountry, setSelectedCountry] = useState<string | null>(null);
  const [selectedCity, setSelectedCity] = useState<string | null>(null);
  const [selectedIndustry, setSelectedIndustry] = useState<string | null>(null);
  const [selectedGradYear, setSelectedGradYear] = useState<number | null>(null);
  const [selectedSkill, setSelectedSkill] = useState<string | null>(null);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [selectedPin, setSelectedPin] = useState<MapAlumniPin | null>(null);
  const [focusTarget, setFocusTarget] = useState<MapFocusTarget | null>(null);
  const [connectedIds, setConnectedIds] = useState<Record<string, boolean>>({});
  const [privacyModalOpen, setPrivacyModalOpen] = useState(false);
  const [activeFilterMenu, setActiveFilterMenu] = useState<'industry' | 'year' | 'skill' | null>(null);

  const loadGlobalData = useCallback(async () => {
    try {
      setLoading(true);
      const [pinsRes, locsRes, chapRes, alumniRes] = await Promise.allSettled([
        api.getGlobalMapPins(200),
        api.getGlobalLocations(),
        api.getGlobalChapters(),
        api.searchAlumni({ limit: 1, verified_only: true }),
      ]);
      setPins(pinsRes.status === 'fulfilled' && Array.isArray(pinsRes.value) ? pinsRes.value : []);
      setLocations(locsRes.status === 'fulfilled' && Array.isArray(locsRes.value) ? locsRes.value : []);
      setChaptersCount(chapRes.status === 'fulfilled' && Array.isArray(chapRes.value) ? chapRes.value.length : 0);
      setTotalEligibleAlumni(alumniRes.status === 'fulfilled' ? (alumniRes.value?.total ?? 0) : 0);
    } catch {
      setPins([]);
      setLocations([]);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadGlobalData();
  }, [loadGlobalData]);

  // Extract working filter options from actual pins
  const filterOptions = useMemo(() => {
    const industries = new Set<string>();
    const years = new Set<number>();
    const skills = new Set<string>();
    for (const p of pins) {
      if (p.industry) industries.add(p.industry);
      if (p.graduation_year) years.add(p.graduation_year);
      if (Array.isArray(p.skills)) {
        for (const s of p.skills) skills.add(s);
      }
    }
    return {
      industries: Array.from(industries).sort(),
      years: Array.from(years).sort((a, b) => b - a),
      skills: Array.from(skills).sort(),
    };
  }, [pins]);

  const filteredPins = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return pins.filter((p) => {
      if (selectedCountry && p.country_name.toLowerCase() !== selectedCountry.toLowerCase()) return false;
      if (selectedIndustry && (p.industry || '').toLowerCase() !== selectedIndustry.toLowerCase()) return false;
      if (selectedGradYear && p.graduation_year !== selectedGradYear) return false;
      if (
        selectedSkill &&
        !(p.skills || []).some((s) => s.toLowerCase() === selectedSkill.toLowerCase())
      ) {
        return false;
      }
      if (
        q &&
        !p.country_name.toLowerCase().includes(q) &&
        !p.city.toLowerCase().includes(q) &&
        !(p.full_name || '').toLowerCase().includes(q) &&
        !(p.current_company || '').toLowerCase().includes(q) &&
        !(p.current_title || '').toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [pins, selectedCountry, selectedIndustry, selectedGradYear, selectedSkill, searchQuery]);

  // Country & city aggregations
  const countryBreakdown = useMemo(() => {
    const counts = new Map<string, number>();
    if (locations.length > 0 && !searchQuery && !selectedIndustry && !selectedGradYear && !selectedSkill) {
      for (const loc of locations) {
        const c = (loc.country || '').trim();
        if (c) counts.set(c, (counts.get(c) || 0) + (loc.alumni_count || 0));
      }
    } else {
      for (const p of filteredPins) {
        const c = (p.country_name || '').trim();
        if (c) counts.set(c, (counts.get(c) || 0) + 1);
      }
    }
    return Array.from(counts.entries())
      .map(([country, alumniCount]) => ({ country, alumniCount }))
      .sort((a, b) => b.alumniCount - a.alumniCount);
  }, [locations, filteredPins, searchQuery, selectedIndustry, selectedGradYear, selectedSkill]);

  const cities = useMemo(() => Array.from(new Set(filteredPins.map((p) => p.city))), [filteredPins]);

  const visibleAlumni = useMemo(() => {
    if (selectedCity) return filteredPins.filter((p) => p.city === selectedCity);
    return filteredPins;
  }, [filteredPins, selectedCity]);

  const hasActiveFilters = Boolean(
    searchQuery || selectedCountry || selectedCity || selectedIndustry || selectedGradYear || selectedSkill
  );

  const clearAllFilters = () => {
    setSearchQuery('');
    setSelectedCountry(null);
    setSelectedCity(null);
    setSelectedIndustry(null);
    setSelectedGradYear(null);
    setSelectedSkill(null);
    setSelectedPin(null);
    setActiveFilterMenu(null);
    setFocusTarget({ lat: 22, lng: 42, zoom: 3, key: Date.now() });
  };

  // Focus map on search match when user submits or clicks a person/city
  const focusPinOnMap = (pin: MapAlumniPin, zoom = 13) => {
    setSelectedPin(pin);
    setSelectedCity(pin.city);
    setFocusTarget({ lat: pin.latitude, lng: pin.longitude, zoom, key: Date.now() });
  };

  const handleSearchChange = (text: string) => {
    setSearchQuery(text);
    if (text.trim().length > 0 && selectedCity) {
      setSelectedCity(null);
    }
    const q = text.trim().toLowerCase();
    if (q.length >= 3) {
      const match = pins.find(
        (p) =>
          p.city.toLowerCase().includes(q) ||
          (p.current_company || '').toLowerCase().includes(q) ||
          (p.full_name || '').toLowerCase().includes(q)
      );
      if (match) {
        setFocusTarget({ lat: match.latitude, lng: match.longitude, zoom: 11, key: Date.now() });
      }
    }
  };

  const handleConnect = async (pin: MapAlumniPin) => {
    setConnectedIds((prev) => ({ ...prev, [pin.id]: true }));
    if (pin.user_id) {
      try {
        await api.connectMember(pin.user_id);
      } catch {
        // Keep optimistic UI state for demo/offline fallback
      }
    }
  };

  const mapHeight = isDesktop
    ? Math.max(540, Math.min(680, Math.round(windowHeight * 0.72)))
    : Math.max(460, Math.min(580, Math.round(windowHeight * 0.64)));

  const renderProfileCardContent = (pin: MapAlumniPin) => {
    const isConnected = Boolean(connectedIds[pin.id]);
    const locationLabel = pin.is_synthetic
      ? 'City-Level Demo'
      : pin.location_source === 'consented_live'
        ? 'Live Consented'
        : 'Declared City';

    return (
      <View>
        <View style={styles.popupHeader}>
          <View style={styles.popupAvatarCircle}>
            <Text style={styles.popupAvatarInitial}>
              {pin.full_name.slice(0, 1).toUpperCase()}
            </Text>
          </View>
          <View style={{ flex: 1 }}>
            <Text style={styles.popupName} numberOfLines={1}>
              {pin.full_name}
            </Text>
            <Text style={styles.popupRole} numberOfLines={1}>
              {pin.current_title || 'MSGI Alumni'}
              {pin.current_company ? ` • ${pin.current_company}` : ''}
            </Text>
          </View>
          <TouchableOpacity
            style={styles.popupCloseBtn}
            onPress={() => setSelectedPin(null)}
            accessibilityLabel="Close profile popup"
          >
            <Text style={styles.popupCloseText}>✕</Text>
          </TouchableOpacity>
        </View>

        <View style={styles.popupBadgeRow}>
          <StatusBadge
            label={pin.is_synthetic ? 'Synthetic Demo' : 'Verified Member'}
            tone={pin.is_synthetic ? 'gold' : 'success'}
          />
          <StatusBadge label={locationLabel} tone="navy" />
          {pin.graduation_year ? (
            <StatusBadge label={`Class of ${pin.graduation_year}`} tone="muted" />
          ) : null}
        </View>

        <Text style={styles.popupLocation}>
          📍 {pin.city}, {pin.country_name}
          {pin.industry ? ` • ${pin.industry}` : ''}
        </Text>

        {pin.skills && pin.skills.length > 0 ? (
          <View style={styles.skillsRow}>
            {pin.skills.slice(0, 4).map((skill) => (
              <View key={skill} style={styles.skillPill}>
                <Text style={styles.skillText}>{skill}</Text>
              </View>
            ))}
          </View>
        ) : null}

        <View style={styles.popupActions}>
          <TouchableOpacity
            style={[styles.popupActionOutline, isConnected && styles.popupConnectedBtn]}
            onPress={() => handleConnect(pin)}
          >
            <Text style={[styles.popupActionOutlineText, isConnected && { color: '#15803D' }]}>
              {isConnected ? '✓ Connected' : 'Connect'}
            </Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={styles.popupActionPrimary}
            onPress={() => router.push('/(tabs)/network')}
          >
            <Text style={styles.popupActionPrimaryText}>Open Profile</Text>
          </TouchableOpacity>
        </View>
      </View>
    );
  };

  return (
    <ModulePageLayout
      activeNavId="map"
      title="Global Connect"
      subtitle="Interactive geographic alumni discovery across cities & chapters"
      icon="🗺️"
      rightSlot={
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
          <StatusBadge label={`${filteredPins.length} Mapped`} tone="gold" />
          <TouchableOpacity
            style={styles.privacyTriggerPill}
            onPress={() => setPrivacyModalOpen(true)}
          >
            <Text style={styles.privacyTriggerText}>🔒 Privacy & Avatar</Text>
          </TouchableOpacity>
        </View>
      }
      refreshing={refreshing}
      onRefresh={() => {
        setRefreshing(true);
        loadGlobalData();
      }}
    >
      {loading ? (
        <ActivityIndicator size="large" color={Colors.primary} style={{ marginVertical: 48 }} />
      ) : (
        <View style={{ gap: Spacing.md }}>
          {/* Main Full-Viewport Geographic Map Workspace */}
          <View style={isWideDesktop ? styles.desktopMapRow : undefined}>
            <View style={[styles.mapViewportWrap, isWideDesktop && { flex: 1 }]}>
              {/* Real Geographic Map */}
              <AlumniMap
                pins={filteredPins}
                selectedCity={selectedCity}
                selectedPin={selectedPin}
                focusTarget={focusTarget}
                height={mapHeight}
                onSelectCity={(city) => setSelectedCity(city)}
                onSelectPin={(pin) => setSelectedPin(pin)}
              />

              {/* Floating Top Search + Filter Bar */}
              <View style={styles.floatingSearchContainer}>
                <View style={styles.floatingSearchBar}>
                  <Text style={styles.searchIcon}>🔍</Text>
                  <TextInput
                    style={styles.floatingSearchInput}
                    placeholder="Search alumni, company, city, or country..."
                    placeholderTextColor={Colors.textMuted}
                    value={searchQuery}
                    onChangeText={handleSearchChange}
                  />
                  {hasActiveFilters ? (
                    <TouchableOpacity style={styles.clearFiltersPill} onPress={clearAllFilters}>
                      <Text style={styles.clearFiltersText}>Clear</Text>
                    </TouchableOpacity>
                  ) : null}
                </View>

                <ScrollView
                  horizontal
                  showsHorizontalScrollIndicator={false}
                  style={styles.filterChipsScroll}
                  contentContainerStyle={{ gap: 6, paddingRight: 16 }}
                >
                  <TouchableOpacity
                    style={[styles.filterPill, Boolean(selectedIndustry) && styles.filterPillActive]}
                    onPress={() => setActiveFilterMenu(activeFilterMenu === 'industry' ? null : 'industry')}
                  >
                    <Text style={[styles.filterPillText, Boolean(selectedIndustry) && styles.filterPillTextActive]}>
                      {selectedIndustry ? `Industry: ${selectedIndustry}` : 'Industry ▾'}
                    </Text>
                  </TouchableOpacity>

                  <TouchableOpacity
                    style={[styles.filterPill, Boolean(selectedGradYear) && styles.filterPillActive]}
                    onPress={() => setActiveFilterMenu(activeFilterMenu === 'year' ? null : 'year')}
                  >
                    <Text style={[styles.filterPillText, Boolean(selectedGradYear) && styles.filterPillTextActive]}>
                      {selectedGradYear ? `Class of ${selectedGradYear}` : 'Grad Year ▾'}
                    </Text>
                  </TouchableOpacity>

                  <TouchableOpacity
                    style={[styles.filterPill, Boolean(selectedSkill) && styles.filterPillActive]}
                    onPress={() => setActiveFilterMenu(activeFilterMenu === 'skill' ? null : 'skill')}
                  >
                    <Text style={[styles.filterPillText, Boolean(selectedSkill) && styles.filterPillTextActive]}>
                      {selectedSkill ? `Skill: ${selectedSkill}` : 'Skills ▾'}
                    </Text>
                  </TouchableOpacity>

                  {cities.slice(0, 6).map((city) => {
                    const active = selectedCity === city;
                    return (
                      <TouchableOpacity
                        key={city}
                        style={[styles.filterPill, active && styles.filterPillActive]}
                        onPress={() => {
                          if (active) {
                            setSelectedCity(null);
                          } else {
                            setSelectedCity(city);
                            const firstInCity = filteredPins.find((p) => p.city === city);
                            if (firstInCity) {
                              setFocusTarget({
                                lat: firstInCity.latitude,
                                lng: firstInCity.longitude,
                                zoom: 12,
                                key: Date.now(),
                              });
                            }
                          }
                        }}
                      >
                        <Text style={[styles.filterPillText, active && styles.filterPillTextActive]}>
                          {city}
                        </Text>
                      </TouchableOpacity>
                    );
                  })}
                </ScrollView>

                {/* Dropdown selector for active filter */}
                {activeFilterMenu ? (
                  <View style={styles.filterDropdown}>
                    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
                      {activeFilterMenu === 'industry' &&
                        [null, ...filterOptions.industries].map((ind) => (
                          <TouchableOpacity
                            key={ind || 'all'}
                            style={[styles.dropdownChip, selectedIndustry === ind && styles.dropdownChipActive]}
                            onPress={() => {
                              setSelectedIndustry(ind);
                              setActiveFilterMenu(null);
                            }}
                          >
                            <Text
                              style={[
                                styles.dropdownChipText,
                                selectedIndustry === ind && styles.dropdownChipTextActive,
                              ]}
                            >
                              {ind || 'All Industries'}
                            </Text>
                          </TouchableOpacity>
                        ))}
                      {activeFilterMenu === 'year' &&
                        [null, ...filterOptions.years].map((yr) => (
                          <TouchableOpacity
                            key={yr ? String(yr) : 'all'}
                            style={[styles.dropdownChip, selectedGradYear === yr && styles.dropdownChipActive]}
                            onPress={() => {
                              setSelectedGradYear(yr);
                              setActiveFilterMenu(null);
                            }}
                          >
                            <Text
                              style={[
                                styles.dropdownChipText,
                                selectedGradYear === yr && styles.dropdownChipTextActive,
                              ]}
                            >
                              {yr ? `Class of ${yr}` : 'All Years'}
                            </Text>
                          </TouchableOpacity>
                        ))}
                      {activeFilterMenu === 'skill' &&
                        [null, ...filterOptions.skills].map((sk) => (
                          <TouchableOpacity
                            key={sk || 'all'}
                            style={[styles.dropdownChip, selectedSkill === sk && styles.dropdownChipActive]}
                            onPress={() => {
                              setSelectedSkill(sk);
                              setActiveFilterMenu(null);
                            }}
                          >
                            <Text
                              style={[
                                styles.dropdownChipText,
                                selectedSkill === sk && styles.dropdownChipTextActive,
                              ]}
                            >
                              {sk || 'All Skills'}
                            </Text>
                          </TouchableOpacity>
                        ))}
                    </ScrollView>
                  </View>
                ) : null}
              </View>

              {/* Floating Profile Popup (Desktop) / Bottom Sheet (Mobile) */}
              {selectedPin ? (
                <View style={isDesktop ? styles.desktopFloatingPopup : styles.mobileBottomSheet}>
                  {!isDesktop ? <View style={styles.sheetHandle} /> : null}
                  {renderProfileCardContent(selectedPin)}
                </View>
              ) : null}
            </View>

            {/* Optional Contextual Alumni Rail on Wide Desktop (No nested scrolling) */}
            {isWideDesktop ? (
              <View style={styles.desktopSideRail}>
                <View style={styles.sideRailHeader}>
                  <Text style={styles.sideRailTitle}>
                    {selectedCity ? `${selectedCity} Alumni` : 'Global Alumni'} ({visibleAlumni.length})
                  </Text>
                  <Text style={styles.sideRailSub}>
                    {chaptersCount} Chapters • {totalEligibleAlumni} Verified
                  </Text>
                </View>

                {visibleAlumni.length === 0 ? (
                  <EmptyState
                    title="No matching alumni"
                    description="Clear active filters to restore global pins."
                  />
                ) : (
                  <View style={{ gap: 8 }}>
                    {visibleAlumni.slice(0, 7).map((a) => {
                      const active = selectedPin?.id === a.id;
                      return (
                        <TouchableOpacity
                          key={a.id}
                          style={[styles.railAlumniCard, active && styles.railAlumniCardActive]}
                          onPress={() => focusPinOnMap(a, 13)}
                        >
                          <View style={styles.railAvatar}>
                            <Text style={styles.railAvatarText}>
                              {a.full_name.slice(0, 1).toUpperCase()}
                            </Text>
                          </View>
                          <View style={{ flex: 1 }}>
                            <Text style={styles.railName} numberOfLines={1}>
                              {a.full_name}
                            </Text>
                            <Text style={styles.railMeta} numberOfLines={1}>
                              {a.current_title || 'Alumni'}
                              {a.current_company ? ` @ ${a.current_company}` : ''}
                            </Text>
                            <Text style={styles.railCity} numberOfLines={1}>
                              📍 {a.city}, {a.country_name}
                            </Text>
                          </View>
                        </TouchableOpacity>
                      );
                    })}
                  </View>
                )}
              </View>
            ) : null}
          </View>

          {/* Country Discovery Bar */}
          {countryBreakdown.length > 0 ? (
            <View style={styles.countryStripWrap}>
              <Text style={styles.countryStripTitle}>
                Global Footprint ({countryBreakdown.length} Countries • {pins.length} Active Map Pins)
              </Text>
              <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
                {countryBreakdown.map((row) => {
                  const active = selectedCountry === row.country;
                  return (
                    <TouchableOpacity
                      key={row.country}
                      style={[styles.countryPill, active && styles.countryPillActive]}
                      onPress={() => {
                        const next = active ? null : row.country;
                        setSelectedCountry(next);
                        setSelectedCity(null);
                        if (next) {
                          const first = pins.find((p) => p.country_name === next);
                          if (first) {
                            setFocusTarget({ lat: first.latitude, lng: first.longitude, zoom: 5, key: Date.now() });
                          }
                        }
                      }}
                    >
                      <Text style={[styles.countryPillText, active && { color: '#FFFFFF' }]}>
                        {row.country} ({row.alumniCount})
                      </Text>
                    </TouchableOpacity>
                  );
                })}
              </ScrollView>
            </View>
          ) : null}
        </View>
      )}

      {/* Privacy & Avatar Consent Modal */}
      <Modal
        visible={privacyModalOpen}
        animationType="slide"
        transparent
        onRequestClose={() => setPrivacyModalOpen(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={styles.modalCard}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Location Privacy & MSGI Avatar</Text>
              <TouchableOpacity onPress={() => setPrivacyModalOpen(false)}>
                <Text style={styles.popupCloseText}>✕</Text>
              </TouchableOpacity>
            </View>
            <ScrollView style={{ maxHeight: 540 }}>
              <GlobalAvatarAndPrivacyPanel
                onUpdated={() => {
                  loadGlobalData();
                }}
              />
            </ScrollView>
          </View>
        </View>
      </Modal>
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  privacyTriggerPill: {
    backgroundColor: '#EFF6FF',
    borderWidth: 1,
    borderColor: Colors.primary,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  privacyTriggerText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '700',
    color: Colors.primary,
  },
  desktopMapRow: {
    flexDirection: 'row',
    gap: Spacing.md,
    alignItems: 'flex-start',
  },
  mapViewportWrap: {
    position: 'relative',
    borderRadius: 18,
    overflow: 'hidden',
  },
  floatingSearchContainer: {
    position: 'absolute',
    top: 14,
    left: 14,
    right: 14,
    zIndex: 600,
    gap: 8,
  },
  floatingSearchBar: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: 'rgba(255,255,255,0.96)',
    borderRadius: BorderRadius.full,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderWidth: 1,
    borderColor: 'rgba(26,54,93,0.16)',
    shadowColor: '#0F172A',
    shadowOpacity: 0.14,
    shadowRadius: 10,
    shadowOffset: { width: 0, height: 3 },
    maxWidth: 540,
  },
  searchIcon: { fontSize: 15, marginRight: 8 },
  floatingSearchInput: {
    flex: 1,
    fontSize: Typography.fontSize.sm,
    color: Colors.text,
    paddingVertical: 2,
  },
  clearFiltersPill: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 10,
    paddingVertical: 4,
    marginLeft: 6,
  },
  clearFiltersText: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: '700',
  },
  filterChipsScroll: {
    maxWidth: '100%',
  },
  filterPill: {
    backgroundColor: 'rgba(255,255,255,0.95)',
    borderWidth: 1,
    borderColor: 'rgba(26,54,93,0.18)',
    borderRadius: BorderRadius.full,
    paddingHorizontal: 12,
    paddingVertical: 6,
    shadowColor: '#0F172A',
    shadowOpacity: 0.08,
    shadowRadius: 4,
    shadowOffset: { width: 0, height: 2 },
  },
  filterPillActive: {
    backgroundColor: Colors.primary,
    borderColor: Colors.primary,
  },
  filterPillText: {
    fontSize: 12,
    fontWeight: '600',
    color: Colors.primary,
  },
  filterPillTextActive: {
    color: '#FFFFFF',
  },
  filterDropdown: {
    backgroundColor: 'rgba(255,255,255,0.98)',
    borderRadius: BorderRadius.md,
    padding: 8,
    borderWidth: 1,
    borderColor: Colors.border,
    maxWidth: 620,
    shadowColor: '#0F172A',
    shadowOpacity: 0.15,
    shadowRadius: 10,
    shadowOffset: { width: 0, height: 4 },
  },
  dropdownChip: {
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: BorderRadius.full,
    backgroundColor: '#F1F5F9',
  },
  dropdownChipActive: {
    backgroundColor: Colors.primary,
  },
  dropdownChipText: {
    fontSize: 12,
    fontWeight: '600',
    color: Colors.text,
  },
  dropdownChipTextActive: {
    color: '#FFFFFF',
  },
  desktopFloatingPopup: {
    position: 'absolute',
    bottom: 18,
    left: 18,
    width: 340,
    backgroundColor: 'rgba(255,255,255,0.98)',
    borderRadius: 16,
    padding: 14,
    borderWidth: 1,
    borderColor: 'rgba(26,54,93,0.16)',
    shadowColor: '#0F172A',
    shadowOpacity: 0.22,
    shadowRadius: 16,
    shadowOffset: { width: 0, height: 6 },
    zIndex: 650,
  },
  mobileBottomSheet: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    backgroundColor: '#FFFFFF',
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    padding: 16,
    paddingTop: 10,
    borderTopWidth: 1,
    borderColor: Colors.border,
    shadowColor: '#0F172A',
    shadowOpacity: 0.24,
    shadowRadius: 16,
    shadowOffset: { width: 0, height: -4 },
    zIndex: 650,
  },
  sheetHandle: {
    width: 40,
    height: 4,
    borderRadius: 2,
    backgroundColor: '#CBD5E1',
    alignSelf: 'center',
    marginBottom: 10,
  },
  popupHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    marginBottom: 8,
  },
  popupAvatarCircle: {
    width: 42,
    height: 42,
    borderRadius: 21,
    backgroundColor: Colors.primary,
    borderWidth: 2,
    borderColor: Colors.accent,
    alignItems: 'center',
    justifyContent: 'center',
  },
  popupAvatarInitial: {
    color: '#FFFFFF',
    fontWeight: '800',
    fontSize: 16,
  },
  popupName: {
    fontSize: Typography.fontSize.md,
    fontWeight: '700',
    color: Colors.primary,
  },
  popupRole: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textSecondary,
    marginTop: 1,
  },
  popupCloseBtn: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: '#F1F5F9',
    alignItems: 'center',
    justifyContent: 'center',
  },
  popupCloseText: {
    fontSize: 14,
    fontWeight: '700',
    color: Colors.textSecondary,
  },
  popupBadgeRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
    marginBottom: 6,
  },
  popupLocation: {
    fontSize: Typography.fontSize.xs,
    color: Colors.text,
    marginBottom: 8,
  },
  skillsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 5,
    marginBottom: 10,
  },
  skillPill: {
    backgroundColor: '#F1F5F9',
    borderRadius: BorderRadius.full,
    paddingHorizontal: 8,
    paddingVertical: 3,
  },
  skillText: {
    fontSize: 11,
    fontWeight: '600',
    color: Colors.primary,
  },
  popupActions: {
    flexDirection: 'row',
    gap: 8,
  },
  popupActionOutline: {
    flex: 1,
    borderWidth: 1,
    borderColor: Colors.primary,
    borderRadius: BorderRadius.md,
    paddingVertical: 8,
    alignItems: 'center',
  },
  popupConnectedBtn: {
    borderColor: '#15803D',
    backgroundColor: '#F0FDF4',
  },
  popupActionOutlineText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '700',
    color: Colors.primary,
  },
  popupActionPrimary: {
    flex: 1,
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.md,
    paddingVertical: 8,
    alignItems: 'center',
  },
  popupActionPrimaryText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '700',
    color: '#FFFFFF',
  },
  desktopSideRail: {
    width: 310,
    backgroundColor: '#FFFFFF',
    borderRadius: 18,
    borderWidth: 1,
    borderColor: Colors.border,
    padding: 14,
  },
  sideRailHeader: {
    marginBottom: 10,
    paddingBottom: 8,
    borderBottomWidth: 1,
    borderBottomColor: Colors.borderLight,
  },
  sideRailTitle: {
    fontSize: Typography.fontSize.md,
    fontWeight: '700',
    color: Colors.primary,
  },
  sideRailSub: {
    fontSize: 11,
    color: Colors.textSecondary,
    marginTop: 2,
  },
  railAlumniCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    padding: 8,
    borderRadius: 12,
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: 'transparent',
  },
  railAlumniCardActive: {
    backgroundColor: '#EFF6FF',
    borderColor: Colors.primary,
  },
  railAvatar: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: Colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  railAvatarText: {
    color: Colors.accent,
    fontWeight: '800',
    fontSize: 14,
  },
  railName: {
    fontSize: 13,
    fontWeight: '700',
    color: Colors.text,
  },
  railMeta: {
    fontSize: 11,
    color: Colors.textSecondary,
  },
  railCity: {
    fontSize: 11,
    color: Colors.primary,
    marginTop: 1,
  },
  countryStripWrap: {
    backgroundColor: '#FFFFFF',
    borderRadius: 14,
    padding: 12,
    borderWidth: 1,
    borderColor: Colors.border,
    gap: 8,
  },
  countryStripTitle: {
    fontSize: 12,
    fontWeight: '700',
    color: Colors.primary,
  },
  countryPill: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: BorderRadius.full,
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: Colors.border,
  },
  countryPillActive: {
    backgroundColor: Colors.primary,
    borderColor: Colors.primary,
  },
  countryPillText: {
    fontSize: 12,
    fontWeight: '600',
    color: Colors.text,
  },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(15,23,42,0.55)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 16,
  },
  modalCard: {
    width: '100%',
    maxWidth: 500,
    backgroundColor: '#FFFFFF',
    borderRadius: 18,
    padding: 16,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 10,
  },
  modalTitle: {
    fontSize: Typography.fontSize.md,
    fontWeight: '700',
    color: Colors.primary,
  },
});
