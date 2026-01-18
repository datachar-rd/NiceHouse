import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../core/constants/route_constants.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/property_card.dart';
import '../../providers/properties_provider.dart';
import '../../../core/widgets/glass_container.dart';

class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  final TextEditingController _searchController = TextEditingController();

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authProvider);
    final user = authState.user;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      body: CustomScrollView(
        slivers: [
          // Modern Premium App Bar
          SliverAppBar(
            expandedHeight: 180,
            floating: false,
            pinned: true,
            stretch: true,
            backgroundColor: Theme.of(context).colorScheme.background,
            flexibleSpace: FlexibleSpaceBar(
              stretchModes: const [StretchMode.zoomBackground, StretchMode.blurBackground],
              background: Stack(
                fit: StackFit.expand,
                children: [
                  Container(
                    decoration: BoxDecoration(
                      gradient: LinearGradient(
                        begin: Alignment.topLeft,
                        end: Alignment.bottomRight,
                        colors: [
                          AppTheme.primaryColor,
                          AppTheme.primaryColor.withOpacity(0.8),
                        ],
                      ),
                    ),
                  ),
                  // Decorative Circles
                  Positioned(
                    top: -50,
                    right: -50,
                    child: Container(
                      width: 200,
                      height: 200,
                      decoration: BoxDecoration(
                        color: Colors.white.withOpacity(0.1),
                        shape: BoxShape.circle,
                      ),
                    ),
                  ),
                ],
              ),
              titlePadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
              title: AnimatedOpacity(
                duration: const Duration(milliseconds: 300),
                opacity: 1.0,
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.end,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      user != null ? '¡Hola, ${user.firstName}!' : '¡Hola!',
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 14,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                    Text(
                      'Tu hogar ideal',
                      style: Theme.of(context).textTheme.displaySmall?.copyWith(
                        color: Colors.white,
                        fontSize: 22,
                      ),
                    ),
                  ],
                ),
              ),
            ),
            actions: [
              Padding(
                padding: const EdgeInsets.only(right: 12),
                child: GlassContainer(
                  borderRadius: 100,
                  blur: 10,
                  opacity: 0.1,
                  child: IconButton(
                    icon: const Icon(Icons.notifications_none_rounded, color: Colors.white),
                    onPressed: () {},
                  ),
                ),
              ),
            ],
          ),

          // Search Section
          SliverToBoxAdapter(
            child: Transform.translate(
              offset: const Offset(0, -15),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 20),
                child: GlassContainer(
                  blur: 20,
                  opacity: isDark ? 0.1 : 0.8,
                  borderRadius: 20,
                  color: isDark ? null : Colors.white,
                  child: TextField(
                    controller: _searchController,
                    readOnly: true,
                    onTap: () => context.go(RouteConstants.search),
                    decoration: InputDecoration(
                      hintText: 'Buscar en RD...',
                      prefixIcon: const Icon(Icons.search_rounded, color: AppTheme.primaryColor),
                      suffixIcon: const Icon(Icons.tune_rounded, color: AppTheme.primaryColor),
                      border: InputBorder.none,
                      enabledBorder: InputBorder.none,
                      focusedBorder: InputBorder.none,
                      contentPadding: const EdgeInsets.symmetric(vertical: 15),
                    ),
                  ),
                ),
              ),
            ),
          ),

          // Main Content
          SliverToBoxAdapter(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _buildSectionHeader('Acciones Rápidas'),
                _buildQuickActions(),
                
                const SizedBox(height: 20),
                _buildSectionHeader('Destacadas', action: 'Ver todas', onActionTap: () {
                  context.push(RouteConstants.featuredProperties);
                }),
                _buildFeaturedProperties(),

                const SizedBox(height: 20),
                _buildSectionHeader('Zonas Populares'),
                _buildPopularLocations(),

                const SizedBox(height: 20),
                _buildSectionHeader('Recientes', action: 'Ver todas', onActionTap: () {
                  context.push(RouteConstants.recentProperties);
                }),
                _buildRecentProperties(),
                
                const SizedBox(height: 100),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSectionHeader(String title, {String? action, VoidCallback? onActionTap}) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            title,
            style: Theme.of(context).textTheme.headlineLarge?.copyWith(
              fontStyle: FontStyle.italic,
              fontSize: 22,
            ),
          ),
          if (action != null)
            TextButton(
              onPressed: onActionTap,
              child: Text(
                action,
                style: const TextStyle(fontWeight: FontWeight.bold),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildLoadingState() {
    return const Center(
      child: Padding(
        padding: EdgeInsets.all(40),
        child: CircularProgressIndicator(),
      ),
    );
  }

  Widget _buildErrorState(String message, VoidCallback onRetry) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.error_outline,
              size: 32,
              color: AppTheme.textSecondary
            ),
            const SizedBox(height: 8),
            Text(
              message,
              style: const TextStyle(color: AppTheme.textSecondary),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 8),
            TextButton(
              onPressed: onRetry,
              child: const Text('Reintentar'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildEmptyState(String message) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Text(
          message,
          style: const TextStyle(color: AppTheme.textSecondary),
        ),
      ),
    );
  }

  Widget _buildQuickActions() {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20),
      child: Row(
        children: [
          _actionCard('Venta', Icons.home_rounded, AppTheme.primaryColor),
          const SizedBox(width: 15),
          _actionCard('Alquiler', Icons.key_rounded, AppTheme.dominicanRed),
        ],
      ),
    );
  }

  Widget _actionCard(String title, IconData icon, Color color) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          color: color.withOpacity(0.05),
          borderRadius: BorderRadius.circular(24),
          border: Border.all(color: color.withOpacity(0.1)),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: color, size: 30),
            const SizedBox(height: 12),
            Text(
              title,
              style: TextStyle(fontWeight: FontWeight.w900, color: color, fontSize: 18),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildFeaturedProperties() {
    debugPrint('🏠 Building featured properties section');
    return SizedBox(
      height: 360,
      child: Consumer(
        builder: (context, ref, _) {
          debugPrint('🔄 Watching featuredPropertiesProvider');
          final async = ref.watch(featuredPropertiesProvider);
          debugPrint('📊 Featured AsyncValue state: isLoading=${async.isLoading}, hasError=${async.hasError}, hasValue=${async.hasValue}');
          return async.when(
            loading: () {
              debugPrint('⏳ Featured: showing loading state');
              return _buildLoadingState();
            },
            error: (e, st) {
              debugPrint('❌ Featured: ERROR - $e');
              debugPrint('Stack: $st');
              return _buildErrorState(
                'Error al cargar propiedades',
                () => ref.refresh(featuredPropertiesProvider),
              );
            },
            data: (items) {
              debugPrint('✅ Featured: got ${items.length} items');
              if (items.isEmpty) {
                debugPrint('⚠️ Featured: list is empty');
                return _buildEmptyState('No hay propiedades destacadas');
              }
              return ListView.builder(
                padding: const EdgeInsets.symmetric(horizontal: 20),
                scrollDirection: Axis.horizontal,
                itemCount: items.length,
                itemBuilder: (context, index) => SizedBox(
                  width: 280,
                  height: 340,
                  child: Container(
                    margin: const EdgeInsets.only(right: 20),
                    child: PropertyCard(
                      property: items[index],
                      onTap: (p) {
                        final id = p['id']?.toString() ?? '';
                        if (id.isEmpty) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(content: Text('Error: Propiedad no disponible')),
                          );
                          return;
                        }
                        context.push(RouteConstants.propertyDetailPath(id));
                      },
                    ),
                  ),
                ),
              );
            },
          );
        },
      ),
    );
  }

  Widget _buildPopularLocations() {
    final locs = ['Punta Cana', 'Santo Domingo', 'Las Terrenas', 'Santiago'];
    return SizedBox(
      height: 120,
      child: ListView.builder(
        padding: const EdgeInsets.symmetric(horizontal: 20),
        scrollDirection: Axis.horizontal,
        itemCount: locs.length,
        itemBuilder: (context, index) => Container(
          width: 160,
          margin: const EdgeInsets.only(right: 12),
          child: ClipRRect(
            borderRadius: BorderRadius.circular(20),
            child: Stack(
              fit: StackFit.expand,
              children: [
                Container(color: AppTheme.primaryColor),
                Positioned.fill(
                  child: Container(
                    decoration: BoxDecoration(
                      gradient: LinearGradient(
                        begin: Alignment.topCenter,
                        end: Alignment.bottomCenter,
                        colors: [Colors.transparent, Colors.black.withOpacity(0.7)],
                      ),
                    ),
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.end,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        locs[index],
                        style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
                      ),
                      const Text('Explorar', style: TextStyle(color: Colors.white70, fontSize: 10)),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildRecentProperties() {
    debugPrint('🏠 Building recent properties section');
    return Consumer(
      builder: (context, ref, _) {
        debugPrint('🔄 Watching recentPropertiesProvider');
        final async = ref.watch(recentPropertiesProvider);
        debugPrint('📊 Recent AsyncValue state: isLoading=${async.isLoading}, hasError=${async.hasError}, hasValue=${async.hasValue}');
        return async.when(
          loading: () {
            debugPrint('⏳ Recent: showing loading state');
            return _buildLoadingState();
          },
          error: (e, st) {
            debugPrint('❌ Recent: ERROR - $e');
            debugPrint('Stack: $st');
            return _buildErrorState(
              'Error al cargar propiedades',
              () => ref.refresh(recentPropertiesProvider),
            );
          },
          data: (items) {
            debugPrint('✅ Recent: got ${items.length} items');
            if (items.isEmpty) {
              debugPrint('⚠️ Recent: list is empty');
              return _buildEmptyState('No hay propiedades recientes');
            }
            return Padding(
              padding: const EdgeInsets.symmetric(horizontal: 20),
              child: Column(
                children: [
                  for (int i = 0; i < items.length; i++) ...[
                    PropertyCard(
                      property: items[i],
                      onTap: (p) {
                        final id = p['id']?.toString() ?? '';
                        if (id.isEmpty) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(content: Text('Error: Propiedad no disponible')),
                          );
                          return;
                        }
                        context.push(RouteConstants.propertyDetailPath(id));
                      },
                    ),
                    if (i < items.length - 1) const SizedBox(height: 12),
                  ],
                ],
              ),
            );
          },
        );
      },
    );
  }
}