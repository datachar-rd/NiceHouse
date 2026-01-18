import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/utils/app_logger.dart';
import '../../data/local/hive_service.dart';

class FavoritesState {
  final Set<String> ids;
  const FavoritesState(this.ids);
}

class FavoritesNotifier extends StateNotifier<FavoritesState> {
  FavoritesNotifier() : super(const FavoritesState({})) {
    _load();
  }

  Future<void> _load() async {
    final list = HiveService.getFavorites();
    state = FavoritesState({...list});
  }

  bool isFavorite(String id) => state.ids.contains(id);

  Future<void> toggle(String id) async {
    if (state.ids.contains(id)) {
      await HiveService.removeFavorite(id);
      final next = {...state.ids}..remove(id);
      state = FavoritesState(next);
      AppLogger.debug('Removed favorite: $id');
    } else {
      await HiveService.addFavorite(id);
      final next = {...state.ids}..add(id);
      state = FavoritesState(next);
      AppLogger.debug('Added favorite: $id');
    }
  }
}

final favoritesProvider =
    StateNotifierProvider<FavoritesNotifier, FavoritesState>((ref) {
      return FavoritesNotifier();
    });
