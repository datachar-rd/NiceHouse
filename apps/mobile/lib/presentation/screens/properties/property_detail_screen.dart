import 'package:cached_network_image/cached_network_image.dart';
import 'package:chewie/chewie.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:video_player/video_player.dart';

import '../../../app/theme.dart';
import '../../providers/favorites_provider.dart';
import '../../providers/property_detail_provider.dart';

class PropertyDetailScreen extends ConsumerWidget {
  final String propertyId;

  const PropertyDetailScreen({
    super.key,
    required this.propertyId,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(propertyDetailProvider(propertyId));
    final favs = ref.watch(favoritesProvider);
    final isFav = favs.ids.contains(propertyId);

    return Scaffold(
      backgroundColor: AppTheme.backgroundColor,
      appBar: AppBar(
        title: Text(state.item?['title'] ?? 'Propiedad'),
        backgroundColor: Colors.white,
        elevation: 0,
        scrolledUnderElevation: 1,
        actions: [
          IconButton(
            icon: Icon(isFav ? Icons.favorite_rounded : Icons.favorite_border_rounded,
                color: isFav ? AppTheme.secondaryColor : null),
            onPressed: () => ref.read(favoritesProvider.notifier).toggle(propertyId),
          ),
          IconButton(
            icon: const Icon(Icons.share_rounded),
            onPressed: () {
              // TODO: Share property deep link
            },
          ),
        ],
      ),
      body: state.loading
          ? const Center(child: CircularProgressIndicator())
          : state.error != null
              ? Padding(
                  padding: const EdgeInsets.all(24),
                  child: Center(child: Text(state.error!)),
                )
              : _buildContent(context, state.item!),
    );
  }

  Widget _buildContent(BuildContext context, Map<String, dynamic> item) {
    final media = (item['media'] as List?)?.cast<Map<String, dynamic>>() ?? const <Map<String, dynamic>>[];
    final lat = item['latitude'] as double?;
    final lon = item['longitude'] as double?;

    return CustomScrollView(
      slivers: [
        SliverToBoxAdapter(
          child: _MediaGallery(media: media),
        ),
        SliverToBoxAdapter(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  item['title'] ?? 'Propiedad',
                  style: Theme.of(context)
                      .textTheme
                      .titleLarge
                      ?.copyWith(color: AppTheme.textPrimary, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    const Icon(Icons.location_on_outlined, size: 18, color: AppTheme.textTertiary),
                    const SizedBox(width: 4),
                    Expanded(
                      child: Text(
                        item['address'] ?? '',
                        style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: AppTheme.textSecondary),
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    if (item['bedrooms'] != null) _chip(Icons.bed_outlined, '${item['bedrooms']} hab'),
                    if (item['bathrooms'] != null) _chip(Icons.bathroom_outlined, '${item['bathrooms']} baños'),
                    if (item['area'] != null) _chip(Icons.square_foot_outlined, '${item['area']} m²'),
                    _chip(Icons.sell_outlined, (item['transaction']?.toString().contains('rent') ?? false) ? 'Alquiler' : 'Venta'),
                  ],
                ),
                const SizedBox(height: 16),
                Text(
                  item['description'] ?? '',
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: AppTheme.textPrimary),
                ),
                const SizedBox(height: 24),
                if (lat != null && lon != null) ...[
                  Text('Ubicación', style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 12),
                  SizedBox(
                    height: 220,
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(12),
                      child: FlutterMap(
                        options: MapOptions(
                          initialCenter: LatLng(lat, lon),
                          initialZoom: 14,
                          interactionOptions: const InteractionOptions(flags: ~InteractiveFlag.rotate),
                        ),
                        children: [
                          TileLayer(
                            urlTemplate: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
                            subdomains: const ['a', 'b', 'c'],
                          ),
                          MarkerLayer(markers: [
                            Marker(
                              width: 40,
                              height: 40,
                              point: LatLng(lat, lon),
                              child: const Icon(Icons.location_pin, color: AppTheme.primaryColor, size: 36),
                            ),
                          ]),
                        ],
                      ),
                    ),
                  ),
                ],
                const SizedBox(height: 24),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _chip(IconData icon, String text) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: AppTheme.backgroundColor,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: Colors.grey.shade200),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: AppTheme.textTertiary),
          const SizedBox(width: 4),
          Text(text, style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
        ],
      ),
    );
  }
}

/// Media gallery that supports both images and videos
class _MediaGallery extends StatefulWidget {
  const _MediaGallery({required this.media});
  final List<Map<String, dynamic>> media;

  @override
  State<_MediaGallery> createState() => _MediaGalleryState();
}

class _MediaGalleryState extends State<_MediaGallery> {
  int index = 0;
  final controller = PageController();

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  bool _isVideo(String? mimeType) {
    return mimeType?.startsWith('video/') ?? false;
  }

  @override
  Widget build(BuildContext context) {
    final media = widget.media;
    return AspectRatio(
      aspectRatio: 4 / 3,
      child: Stack(
        children: [
          PageView.builder(
            controller: controller,
            onPageChanged: (i) => setState(() => index = i),
            itemCount: media.isEmpty ? 1 : media.length,
            itemBuilder: (context, i) {
              if (media.isEmpty) {
                return Container(
                  color: Colors.grey.shade200,
                  child: const Icon(Icons.image_not_supported_outlined, size: 40, color: AppTheme.textTertiary),
                );
              }

              final item = media[i];
              final url = item['url'] as String? ?? '';
              final mimeType = item['mime_type'] as String?;
              final thumbnailUrl = item['thumbnail_url'] as String?;

              if (_isVideo(mimeType)) {
                return _VideoPlayerWidget(
                  videoUrl: url,
                  thumbnailUrl: thumbnailUrl,
                );
              }

              return CachedNetworkImage(
                imageUrl: url,
                fit: BoxFit.cover,
                placeholder: (c, u) => Container(color: Colors.grey.shade200),
                errorWidget: (c, u, e) => Container(
                  color: Colors.grey.shade200,
                  child: const Icon(Icons.image_not_supported_outlined, size: 40, color: AppTheme.textTertiary),
                ),
              );
            },
          ),
          // Media type indicator
          if (media.isNotEmpty && _isVideo(media[index]['mime_type'] as String?))
            Positioned(
              top: 12,
              left: 12,
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                decoration: BoxDecoration(
                  color: Colors.black54,
                  borderRadius: BorderRadius.circular(4),
                ),
                child: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.videocam_rounded, size: 16, color: Colors.white),
                    SizedBox(width: 4),
                    Text('Video', style: TextStyle(color: Colors.white, fontSize: 12)),
                  ],
                ),
              ),
            ),
          // Page indicator dots
          if (media.length > 1)
            Positioned(
              bottom: 12,
              left: 0,
              right: 0,
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: List.generate(media.length, (i) {
                  final active = i == index;
                  final isVideo = _isVideo(media[i]['mime_type'] as String?);
                  return AnimatedContainer(
                    duration: const Duration(milliseconds: 200),
                    margin: const EdgeInsets.symmetric(horizontal: 3),
                    width: active ? 20 : 8,
                    height: 8,
                    decoration: BoxDecoration(
                      color: active ? Colors.white : Colors.white70,
                      borderRadius: BorderRadius.circular(4),
                      border: isVideo ? Border.all(color: Colors.white, width: 1) : null,
                    ),
                    child: isVideo && !active
                        ? const Center(
                            child: Icon(Icons.play_arrow, size: 6, color: Colors.white),
                          )
                        : null,
                  );
                }),
              ),
            ),
        ],
      ),
    );
  }
}

/// Video player widget with play/pause controls
class _VideoPlayerWidget extends StatefulWidget {
  const _VideoPlayerWidget({
    required this.videoUrl,
    this.thumbnailUrl,
  });

  final String videoUrl;
  final String? thumbnailUrl;

  @override
  State<_VideoPlayerWidget> createState() => _VideoPlayerWidgetState();
}

class _VideoPlayerWidgetState extends State<_VideoPlayerWidget> {
  VideoPlayerController? _videoController;
  ChewieController? _chewieController;
  bool _isInitialized = false;
  bool _hasError = false;
  bool _showThumbnail = true;

  @override
  void initState() {
    super.initState();
    _initializeVideo();
  }

  Future<void> _initializeVideo() async {
    try {
      _videoController = VideoPlayerController.networkUrl(Uri.parse(widget.videoUrl));
      await _videoController!.initialize();

      _chewieController = ChewieController(
        videoPlayerController: _videoController!,
        autoPlay: false,
        looping: false,
        showControls: true,
        allowFullScreen: true,
        allowMuting: true,
        placeholder: widget.thumbnailUrl != null
            ? CachedNetworkImage(
                imageUrl: widget.thumbnailUrl!,
                fit: BoxFit.cover,
              )
            : Container(color: Colors.black),
        errorBuilder: (context, errorMessage) {
          return Container(
            color: Colors.grey.shade900,
            child: Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(Icons.error_outline, size: 40, color: Colors.white54),
                  const SizedBox(height: 8),
                  Text(
                    'Error al cargar video',
                    style: TextStyle(color: Colors.white54),
                  ),
                ],
              ),
            ),
          );
        },
      );

      if (mounted) {
        setState(() {
          _isInitialized = true;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _hasError = true;
        });
      }
    }
  }

  void _playVideo() {
    setState(() {
      _showThumbnail = false;
    });
    _chewieController?.play();
  }

  @override
  void dispose() {
    _chewieController?.dispose();
    _videoController?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_hasError) {
      return Container(
        color: Colors.grey.shade200,
        child: const Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.videocam_off_outlined, size: 40, color: AppTheme.textTertiary),
              SizedBox(height: 8),
              Text(
                'Error al cargar video',
                style: TextStyle(color: AppTheme.textSecondary),
              ),
            ],
          ),
        ),
      );
    }

    // Show thumbnail with play button until user taps
    if (_showThumbnail && widget.thumbnailUrl != null) {
      return GestureDetector(
        onTap: _isInitialized ? _playVideo : null,
        child: Stack(
          fit: StackFit.expand,
          children: [
            CachedNetworkImage(
              imageUrl: widget.thumbnailUrl!,
              fit: BoxFit.cover,
              placeholder: (c, u) => Container(color: Colors.grey.shade200),
              errorWidget: (c, u, e) => Container(color: Colors.grey.shade900),
            ),
            Center(
              child: Container(
                width: 64,
                height: 64,
                decoration: BoxDecoration(
                  color: Colors.black54,
                  borderRadius: BorderRadius.circular(32),
                ),
                child: _isInitialized
                    ? const Icon(Icons.play_arrow_rounded, size: 40, color: Colors.white)
                    : const SizedBox(
                        width: 24,
                        height: 24,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
                        ),
                      ),
              ),
            ),
          ],
        ),
      );
    }

    // Show loading state
    if (!_isInitialized) {
      return Container(
        color: Colors.grey.shade900,
        child: const Center(
          child: CircularProgressIndicator(
            valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
          ),
        ),
      );
    }

    // Show video player
    return Chewie(controller: _chewieController!);
  }
}
