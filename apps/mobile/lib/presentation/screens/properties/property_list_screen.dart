import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../app/theme.dart';
import 'package:go_router/go_router.dart';
import '../../providers/properties_provider.dart';
import '../../widgets/property_card.dart';

class PropertyListScreen extends ConsumerStatefulWidget {
  final PropertiesFilters? initialFilters;

  const PropertyListScreen({super.key, this.initialFilters});

  @override
  ConsumerState<PropertyListScreen> createState() => _PropertyListScreenState();
}

class _PropertyListScreenState extends ConsumerState<PropertyListScreen> {
  bool _filtersApplied = false;

  @override
  void initState() {
    super.initState();
    // Apply initial filters after the first frame
    if (widget.initialFilters != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!_filtersApplied) {
          _filtersApplied = true;
          ref.read(propertiesProvider.notifier).setFilters(widget.initialFilters!);
          ref.read(propertiesProvider.notifier).refresh();
        }
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    void _openFilters() async {
      final current = ref.read(propertiesProvider);
      final initial = current.filters;
      final result = await showModalBottomSheet<_FiltersResult>(
        context: context,
        isScrollControlled: true,
        builder: (ctx) => _FiltersSheet(initial: initial),
      );
      if (result != null) {
        ref.read(propertiesProvider.notifier).setFilters(result.toFilters());
        await ref.read(propertiesProvider.notifier).refresh();
      }
    }
    return Scaffold(
      backgroundColor: AppTheme.backgroundColor,
      appBar: AppBar(
        title: const Text('Propiedades'),
        backgroundColor: Colors.white,
        elevation: 0,
        scrolledUnderElevation: 1,
        actions: [
          IconButton(
            icon: const Icon(Icons.tune_rounded),
            onPressed: _openFilters,
          ),
          IconButton(
            icon: const Icon(Icons.map_rounded),
            onPressed: () {
              // TODO: Show map view
            },
          ),
        ],
      ),
      body: Consumer(
        builder: (context, ref, _) {
          final state = ref.watch(propertiesProvider);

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
                    const Icon(Icons.error_outline, size: 48, color: AppTheme.textSecondary),
                    const SizedBox(height: 12),
                    Text(state.error!, textAlign: TextAlign.center),
                    const SizedBox(height: 12),
                    ElevatedButton(
                      onPressed: () => ref.read(propertiesProvider.notifier).refresh(),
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
              if (sn.metrics.pixels >= sn.metrics.maxScrollExtent - 200 && !state.loading && state.hasMore) {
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
                      context.push('/properties/${p['id']}');
                    },
                  );
                },
              ),
            ),
          );
        },
      ),
    );
  }
}

class _FiltersResult {
  final String? q;
  final String? transaction;
  final String? type;
  final int? minPrice;
  final int? maxPrice;
  final String? city;
  final bool? featured;

  _FiltersResult({this.q, this.transaction, this.type, this.minPrice, this.maxPrice, this.city, this.featured});

  PropertiesFilters toFilters() => PropertiesFilters(
        q: q,
        transaction: transaction,
        type: type,
        minPrice: minPrice,
        maxPrice: maxPrice,
        city: city,
        featured: featured,
      );
}

class _FiltersSheet extends StatefulWidget {
  const _FiltersSheet({required this.initial});
  final PropertiesFilters initial;

  @override
  State<_FiltersSheet> createState() => _FiltersSheetState();
}

class _FiltersSheetState extends State<_FiltersSheet> {
  String? transaction;
  String? type;
  String? city;
  bool? featured;
  final minCtrl = TextEditingController();
  final maxCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    transaction = widget.initial.transaction;
    type = widget.initial.type;
    city = widget.initial.city;
    featured = widget.initial.featured;
    if (widget.initial.minPrice != null) minCtrl.text = widget.initial.minPrice.toString();
    if (widget.initial.maxPrice != null) maxCtrl.text = widget.initial.maxPrice.toString();
  }

  @override
  void dispose() {
    minCtrl.dispose();
    maxCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text('Filtros', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
                  TextButton(
                    onPressed: () => Navigator.pop(context, _FiltersResult()),
                    child: const Text('Limpiar'),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              const Text('Transacción', style: TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 8),
              Wrap(spacing: 8, children: [
                ChoiceChip(
                  label: const Text('Comprar'),
                  selected: transaction == 'sale',
                  onSelected: (s) => setState(() => transaction = s ? 'sale' : null),
                ),
                ChoiceChip(
                  label: const Text('Alquilar'),
                  selected: transaction == 'rent',
                  onSelected: (s) => setState(() => transaction = s ? 'rent' : null),
                ),
              ]),
              const SizedBox(height: 16),
              const Text('Rango de precio (RD\$)', style: TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 8),
              Row(children: [
                Expanded(
                  child: TextField(
                    controller: minCtrl,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(labelText: 'Mínimo'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: TextField(
                    controller: maxCtrl,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(labelText: 'Máximo'),
                  ),
                ),
              ]),
              const SizedBox(height: 16),
              const Text('Tipo de propiedad', style: TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 8),
              Wrap(spacing: 8, children: [
                for (final t in ['house', 'apartment', 'condo', 'land'])
                  ChoiceChip(
                    label: Text(t),
                    selected: type == t,
                    onSelected: (s) => setState(() => type = s ? t : null),
                  ),
              ]),
              const SizedBox(height: 16),
              const Text('Ciudad', style: TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 8),
              TextField(
                decoration: const InputDecoration(hintText: 'p. ej. Santo Domingo'),
                onChanged: (v) => city = v,
              ),
              const SizedBox(height: 12),
              Row(children: [
                Checkbox(
                  value: featured ?? false,
                  onChanged: (v) => setState(() => featured = v),
                ),
                const Text('Solo destacadas'),
              ]),
              const SizedBox(height: 16),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: () {
                    Navigator.pop(
                      context,
                      _FiltersResult(
                        transaction: transaction,
                        type: type,
                        city: city,
                        featured: featured,
                        minPrice: int.tryParse(minCtrl.text),
                        maxPrice: int.tryParse(maxCtrl.text),
                      ),
                    );
                  },
                  child: const Text('Aplicar filtros'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
