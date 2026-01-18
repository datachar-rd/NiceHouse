import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../core/constants/route_constants.dart';
import '../../providers/properties_provider.dart';
import '../../widgets/property_card.dart';

class FilteredPropertiesScreen extends ConsumerStatefulWidget {
  final String title;
  final PropertiesFilters filters;

  const FilteredPropertiesScreen({
    super.key,
    required this.title,
    required this.filters,
  });

  @override
  ConsumerState<FilteredPropertiesScreen> createState() =>
      _FilteredPropertiesScreenState();
}

class _FilteredPropertiesScreenState
    extends ConsumerState<FilteredPropertiesScreen> {
  @override
  void initState() {
    super.initState();
    // Use addPostFrameCallback to safely modify provider after first frame
    // This prevents "modifying provider during lifecycle" error
    // TODO: Refactor to use provider.family for proper instance isolation
    WidgetsBinding.instance.addPostFrameCallback((_) {
      ref.read(propertiesProvider.notifier).setFilters(widget.filters);
      ref.read(propertiesProvider.notifier).refresh();
    });
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(propertiesProvider);

    return Scaffold(
      backgroundColor: AppTheme.backgroundColor,
      appBar: AppBar(
        title: Text(widget.title),
        backgroundColor: Colors.white,
        elevation: 0,
        scrolledUnderElevation: 1,
      ),
      body: _buildBody(state),
    );
  }

  Widget _buildBody(PropertiesState state) {
    if (state.loading && state.items.isEmpty) {
      return const Center(child: CircularProgressIndicator());
    }

    if (state.error != null && state.items.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.error_outline,
                  size: 48, color: AppTheme.textSecondary),
              const SizedBox(height: 12),
              Text(state.error!, textAlign: TextAlign.center),
              const SizedBox(height: 12),
              ElevatedButton(
                onPressed: () =>
                    ref.read(propertiesProvider.notifier).refresh(),
                child: const Text('Reintentar'),
              ),
            ],
          ),
        ),
      );
    }

    if (state.items.isEmpty) {
      return const Center(child: Text('No se encontraron propiedades'));
    }

    return NotificationListener<ScrollNotification>(
      onNotification: (sn) {
        if (sn.metrics.pixels >= sn.metrics.maxScrollExtent - 200 &&
            !state.loading &&
            state.hasMore) {
          ref.read(propertiesProvider.notifier).loadMore();
        }
        return false;
      },
      child: RefreshIndicator(
        onRefresh: () => ref.read(propertiesProvider.notifier).refresh(),
        child: ListView.separated(
          padding: const EdgeInsets.all(16),
          itemCount: state.items.length + (state.loading ? 1 : 0),
          separatorBuilder: (_, __) => const SizedBox(height: 12),
          itemBuilder: (context, index) {
            if (index >= state.items.length) {
              return const Padding(
                padding: EdgeInsets.symmetric(vertical: 16),
                child: Center(child: CircularProgressIndicator()),
              );
            }
            final item = state.items[index];
            return PropertyCard(
              property: item,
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
            );
          },
        ),
      ),
    );
  }
}
