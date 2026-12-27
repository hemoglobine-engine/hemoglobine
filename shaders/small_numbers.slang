// Apple graphics cards work faster with numbers of 16 bits. In Vulkan a card has to offer them, and older ones do not. So there they have 32 bits.
// A small number has 11 bits for its digits and goes up to 65504: enough for a colour or a weight, and too little for a place or a sum of squares.
#if defined(HAS_SMALL_NUMBERS)
typealias small = half;
typealias small3 = half3;
#else
typealias small = float;
typealias small3 = float3;
#endif
